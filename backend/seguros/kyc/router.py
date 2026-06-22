"""
Router KYC. Se monta bajo /seguros/kyc (anidado en el router de seguros).

Endpoints:
  POST /seguros/kyc/verificar              → corre la verificación, emite certificado.
  GET  /seguros/kyc/certificado/{id}       → recupera y RE-VERIFICA la integridad
                                             (lo que haría un auditor de la CMF).
  GET  /seguros/kyc/health
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from .. import rut as rut_mod
from . import integrity, providers, service
from .models import KYCResponse, VerificationRequest

router = APIRouter(prefix="/kyc", tags=["kyc"])


@router.get("/health")
def health():
    return {"ok": True,
            "cadena_proveedores": [p.nombre for p in providers.cadena_proveedores()],
            "umbral_liveness": service.LIVENESS_MIN,
            "umbral_face_match": service.FACE_MATCH_MIN}


@router.post("/verificar", response_model=KYCResponse)
def verificar(req: VerificationRequest):
    # Dato biométrico = dato sensible: sin consentimiento explícito no se procesa.
    if not req.consent_biometrico:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Se requiere consentimiento para el tratamiento de datos "
                   "biométricos (Ley 21.719).")
    if not rut_mod.es_valido(req.rut):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El RUT ingresado no es válido.")
    return service.verificar(req)


@router.get("/certificado/{certificado_id}")
def auditar_certificado(certificado_id: str):
    """Recupera el certificado y recomputa su hash: prueba forense de no-manipulación."""
    fila = next((v for v in reversed(service.VERIFICACIONES)
                 if v.get("certificado_id") == certificado_id), None)
    if fila is None:
        raise HTTPException(status_code=404, detail="Certificado no encontrado.")

    payload = {k: fila[k] for k in (
        "rut", "proveedor", "proveedor_tx_id", "decision",
        "documento_valido", "liveness_score", "face_match_score", "verificado_at")}
    integro = integrity.verificar_certificado(
        payload, fila["prev_hash"], fila["certificado_id"])
    return {"certificado_id": certificado_id, "integro": integro,
            "payload": payload, "prev_hash": fila["prev_hash"]}
