"""
Orquestación de la verificación KYC.

Flujo:
  1. Política de umbrales propia (defensa en profundidad): no confiamos solo en el
     'aprobado' del proveedor; exigimos liveness y face-match mínimos nuestros.
  2. Cadena de proveedores: se intenta el primario; si lanza o queda inconcluso,
     se prueba el siguiente.
  3. Si ningún proveedor concluye → se escala al agente humano (el cliente NUNCA
     queda sin respuesta) y la decisión final es 'revision_manual'.
  4. Toda verificación —aprobada, rechazada o escalada— emite un Certificado de
     Integridad y se persiste (best-effort).
"""

from __future__ import annotations

from datetime import datetime, timezone

from .. import db as sb            # cliente Supabase propio de Seguros
from .. import notify              # canal WhatsApp propio de Seguros
from .. import rut as rut_mod
from . import integrity, providers
from .models import (CertificadoIntegridad, Decision, KYCResponse,
                     VerificationRequest, VerificationResult)

# Umbrales de política propia. Aunque el proveedor apruebe, por debajo de esto
# mandamos a revisión humana (más vale un falso-positivo escalado que un fraude).
LIVENESS_MIN = 0.85
FACE_MATCH_MIN = 0.80

# Espejos en memoria (demo / diagnóstico).
VERIFICACIONES: list[dict] = []
REVISIONES_MANUALES: list[dict] = []


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _aprobado_por_politica(r: VerificationResult) -> bool:
    return (r.decision == Decision.aprobado
            and r.documento_valido
            and r.liveness_score >= LIVENESS_MIN
            and r.face_match_score >= FACE_MATCH_MIN)


def _escalar_a_humano(req: VerificationRequest, motivo: str) -> None:
    """Crea una tarea de revisión manual y avisa al agente humano (cuñado)."""
    review = {
        "rut": rut_mod.normalizar(req.rut), "lead_id": req.lead_id,
        "motivo": motivo, "estado": "pendiente", "created_at": _ahora(),
    }
    REVISIONES_MANUALES.append(review)
    del REVISIONES_MANUALES[:-200]

    if sb.is_configured():
        try:
            sb.client().table("seguros_kyc_revision_manual").insert(review).execute()
        except Exception:  # noqa: BLE001 — la cola no debe romper la respuesta al cliente
            pass

    # Aviso por el canal WhatsApp propio de Seguros (best-effort).
    notify.avisar_revision_kyc(rut_mod.formatear_humano(req.rut), motivo)


def _emitir_certificado(rut_norm: str, decision: Decision,
                        r: VerificationResult | None) -> CertificadoIntegridad:
    """Arma el payload canónico de los hechos y lo sella en la cadena de hashes."""
    payload = {
        "rut": rut_norm,
        "proveedor": r.proveedor if r else "(ninguno)",
        "proveedor_tx_id": r.proveedor_tx_id if r else "",
        "decision": decision.value,
        "documento_valido": r.documento_valido if r else False,
        "liveness_score": r.liveness_score if r else 0.0,
        "face_match_score": r.face_match_score if r else 0.0,
        "verificado_at": _ahora(),
    }
    sello = integrity.ledger.append(payload)
    cert = CertificadoIntegridad(
        certificado_id=sello["certificado_id"], rut=rut_norm, decision=decision,
        proveedor=payload["proveedor"], payload_hash=sello["payload_hash"],
        prev_hash=sello["prev_hash"], emitido_at=payload["verificado_at"])

    fila = {**payload, "lead_id": None,
            "payload_hash": cert.payload_hash, "prev_hash": cert.prev_hash,
            "certificado_id": cert.certificado_id}
    VERIFICACIONES.append(fila)
    del VERIFICACIONES[:-200]
    if sb.is_configured():
        try:
            sb.client().table("seguros_kyc_verificaciones").insert(fila).execute()
        except Exception:  # noqa: BLE001
            pass
    return cert


def verificar(req: VerificationRequest) -> KYCResponse:
    rut_norm = rut_mod.normalizar(req.rut)
    ultimo: VerificationResult | None = None

    for proveedor in providers.cadena_proveedores():
        try:
            r = proveedor.verify(req)
        except Exception:  # noqa: BLE001 — proveedor caído → probar el siguiente
            continue
        ultimo = r
        if r.decision == Decision.rechazado:
            cert = _emitir_certificado(rut_norm, Decision.rechazado, r)
            return KYCResponse(
                rut=rut_norm, decision=Decision.rechazado, proveedor=r.proveedor,
                certificado=cert, requiere_revision_humana=False,
                mensaje="No pudimos validar tu identidad con los datos entregados.")
        if _aprobado_por_politica(r):
            cert = _emitir_certificado(rut_norm, Decision.aprobado, r)
            return KYCResponse(
                rut=rut_norm, decision=Decision.aprobado, proveedor=r.proveedor,
                certificado=cert, requiere_revision_humana=False,
                mensaje="¡Identidad verificada! Ya eres cliente verificado.")
        # inconcluso o bajo umbral → siguiente proveedor de la cadena.

    # Ningún proveedor concluyó → fallback humano (sin callejón sin salida).
    motivo = (ultimo.motivo if ultimo and ultimo.motivo
              else "Proveedores no disponibles o verificación inconclusa")
    _escalar_a_humano(req, motivo)
    cert = _emitir_certificado(rut_norm, Decision.revision_manual, ultimo)
    return KYCResponse(
        rut=rut_norm, decision=Decision.revision_manual,
        proveedor=ultimo.proveedor if ultimo else "(ninguno)",
        certificado=cert, requiere_revision_humana=True,
        mensaje="Estamos validando tus datos. Un asesor te contactará en breve "
                "para completar tu verificación.")
