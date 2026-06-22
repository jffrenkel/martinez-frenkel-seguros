"""
Router del cotizador — Martínez Frenkel Seguros Tech (MVP Fase 1).

Orquesta a todo el equipo en un solo endpoint POST /seguros/cotizar:
  1. Estratega Legal  → exige consentimiento (Ley 21.719) ANTES de procesar.
  2. Ing. de Datos    → valida y normaliza el RUT (módulo 11, antifraude).
  3. Arquitecto       → consulta a todas las aseguradoras (patrón Adapter).
  4. Estratega Legal  → arma la asesoría (deber DFL 251) y aplica el gate CMF.
  5. Persistencia     → guarda el lead (best-effort, no-op en demo).

Se monta sobre la app existente con app.include_router(seguros_router).
"""

from __future__ import annotations

import re

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from . import adapters, asesor, compliance, firma, notify, ocr, preflight, rut, solicitud
from .models import (Contacto, CotizacionRequest, CotizacionResponse, OpcionCurada,
                     Ramo, Vehiculo)
from .ocr import ExtraccionRequest, ExtraccionResult
from .store import guardar_lead

router = APIRouter(prefix="/seguros", tags=["seguros"])

# Subsistema KYC (verificación de identidad) montado en /seguros/kyc.
from .kyc.router import router as kyc_router
router.include_router(kyc_router)

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

RAMOS_PUBLICOS: list[dict] = [
    {"id": "automotriz", "nombre": "Seguro Automotriz", "activo": True},
    {"id": "hogar", "nombre": "Seguro de Hogar", "activo": False},
    {"id": "vida", "nombre": "Seguro de Vida", "activo": False},
]


@router.get("/health")
def health():
    return {
        "ok": True,
        "puede_emitir": compliance.puede_emitir(),
        "aseguradoras": [c.nombre for c in adapters.REGISTRY],
    }


@router.get("/ramos")
def ramos():
    """Ramos ofrecidos en la web. En Fase 1 solo automotriz está activo."""
    return {"ramos": RAMOS_PUBLICOS}


@router.post("/cotizar", response_model=CotizacionResponse)
def cotizar(req: CotizacionRequest):
    # 1) Base de licitud: sin consentimiento explícito no se procesa nada (DEC-005).
    if not req.consent_datos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes aceptar el tratamiento de tus datos para cotizar (Ley 21.719).",
        )

    # 2) Validación de identidad básica (antifraude DEC-004).
    if not rut.es_valido(req.contacto.rut):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El RUT ingresado no es válido.",
        )
    if not _EMAIL_RE.match(req.contacto.email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="El email ingresado no es válido.",
        )

    rut_normalizado = rut.normalizar(req.contacto.rut)

    # 3) PRE-FLIGHT (Shadow Broker): ¿es asegurable este riesgo, en tiempo real?
    veredicto = preflight.evaluar(req)

    # 4) Caso ROJO → se escala a los socios y NO se ofrece contratación
    #    (Gestión de Excepciones: nunca aceptar riesgo fuera de norma).
    if not veredicto.asegurable:
        notify.escalar_caso_rojo(
            resumen=f"Riesgo no asegurable ({req.ramo})",
            rut=rut_normalizado, razones=veredicto.razones)
        lead_id = guardar_lead({
            "ramo": req.ramo, "rut": rut_normalizado, "nombre": req.contacto.nombre,
            "email": req.contacto.email, "telefono": req.contacto.telefono,
            "comuna": req.contacto.comuna, "origen": req.origen,
            "consent_datos": req.consent_datos, "consent_contacto": req.consent_contacto,
            "n_quotes": 0, "recomendacion": "CASO ROJO — revisión de socios",
            "estado": "rojo",
        })
        return CotizacionResponse(
            lead_id=lead_id, ramo=req.ramo, rut_normalizado=rut_normalizado,
            puede_emitir=False, veredicto=veredicto, opciones=[],
            requiere_revision=True,
            asesoria=compliance.construir_asesoria(req, []),
            mensaje_legal=("Detectamos que este riesgo requiere revisión de uno de "
                           "nuestros asesores antes de continuar. Te contactaremos."))

    # 5) Cotización multi-aseguradora (Adapter) → curada en 3 opciones (Regla de Tres).
    quotes = adapters.cotizar_todas(req)
    opciones = asesor.curar(quotes, req.diagnostico)
    asesoria = compliance.construir_asesoria(req, quotes)

    # 6) Persistencia best-effort (minimización de datos: sin patente).
    lead_id = guardar_lead({
        "ramo": req.ramo, "rut": rut_normalizado, "nombre": req.contacto.nombre,
        "email": req.contacto.email, "telefono": req.contacto.telefono,
        "comuna": req.contacto.comuna, "origen": req.origen,
        "consent_datos": req.consent_datos, "consent_contacto": req.consent_contacto,
        "n_quotes": len(quotes), "recomendacion": asesoria.recomendacion,
        "estado": "amarillo" if veredicto.semaforo.value == "amarillo" else "nuevo",
    })

    return CotizacionResponse(
        lead_id=lead_id, ramo=req.ramo, rut_normalizado=rut_normalizado,
        puede_emitir=compliance.puede_emitir(), veredicto=veredicto,
        opciones=opciones, requiere_revision=False,
        asesoria=asesoria, mensaje_legal=compliance.mensaje_legal())


# ───────────────────── Auto-documentación + Firma ─────────────────────

class SolicitudRequest(BaseModel):
    lead_id: str
    contacto: Contacto
    vehiculo: Vehiculo | None = None
    opcion: OpcionCurada


@router.post("/solicitud")
def generar_solicitud(req: SolicitudRequest):
    """Genera la Solicitud de Seguro oficial (sellada con hash), lista para firma."""
    doc = solicitud.generar(req.contacto, req.vehiculo, req.opcion, req.lead_id)
    return {"folio_integridad": doc["folio_integridad"],
            "emitido_at": doc["emitido_at"], "html": doc["html"], "datos": {
                k: doc[k] for k in ("asegurado", "vehiculo", "plan")}}


class FirmaRequest(BaseModel):
    folio_documento: str
    rut: str
    telefono: str | None = None


@router.post("/firmar")
def firmar(req: FirmaRequest):
    """Cierra la póliza con Firma Electrónica Avanzada (Adapter). Dispara WhatsApp."""
    if not rut.es_valido(req.rut):
        raise HTTPException(status_code=422, detail="RUT inválido.")
    evidencia = firma.proveedor_firma().firmar(req.folio_documento, rut.normalizar(req.rut))
    if req.telefono:
        notify.solicitar_firma(req.telefono, f"https://mf-seguros.cl/firma/{evidencia['folio_firma']}",
                               "Tu póliza está lista para firmar")
    return {"firmado": True, **evidencia}


@router.get("/excepciones")
def panel_excepciones():
    """Panel de socios: casos rojos escalados (Joseph y el cuñado)."""
    return {"casos": list(reversed(notify.PANEL_EXCEPCIONES))}


# ───────────────────── Zero-Touch OCR (autocompletar) ─────────────────────

@router.post("/ocr/extraer", response_model=ExtraccionResult)
def ocr_extraer(req: ExtraccionRequest):
    """Lee un documento subido y devuelve los campos para rellenar el formulario.
    Los campos de baja confianza vienen en `faltantes` para que el cliente confirme."""
    return ocr.extraer(req)
