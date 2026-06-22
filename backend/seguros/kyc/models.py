"""Modelos del subsistema KYC (Pydantic v2)."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Decision(str, Enum):
    aprobado = "aprobado"
    rechazado = "rechazado"
    inconcluso = "inconcluso"            # el proveedor no pudo concluir
    revision_manual = "revision_manual"  # escalado al agente humano (fallback)


class VerificationRequest(BaseModel):
    """Entrada de la verificación.

    En producción, la cédula y la selfie NO pasan por nuestro backend: el SDK del
    proveedor las captura en el dispositivo y nos devuelve un id de sesión. Acá
    solo viajan referencias, jamás imágenes (minimización de datos, DEC-005).
    """
    rut: str = Field(min_length=3, max_length=15)
    lead_id: str | None = None
    sesion_proveedor: str | None = None   # id de sesión devuelto por el SDK
    consent_biometrico: bool = Field(
        description="Consentimiento EXPLÍCITO para tratar datos biométricos "
                    "(dato sensible, Ley 21.719).")
    # Solo para la demo determinística (sin proveedor real conectado):
    demo_hint: str | None = Field(default=None, description="solo demo/testing")


class VerificationResult(BaseModel):
    """Lo que devuelve un Adapter de proveedor. `raw` se descarta antes de persistir."""
    proveedor: str
    decision: Decision
    documento_valido: bool
    liveness_score: float = 0.0
    face_match_score: float = 0.0
    proveedor_tx_id: str = ""
    motivo: str | None = None


class CertificadoIntegridad(BaseModel):
    """Huella inmutable de una verificación. `certificado_id` es el hash del registro."""
    certificado_id: str        # sha256(prev_hash + payload_hash) — el "folio" forense
    rut: str
    decision: Decision
    proveedor: str
    payload_hash: str          # sha256 del JSON canónico de los hechos verificados
    prev_hash: str             # encadena con el certificado anterior (tamper-evident)
    emitido_at: str


class KYCResponse(BaseModel):
    rut: str
    decision: Decision
    proveedor: str
    certificado: CertificadoIntegridad
    requiere_revision_humana: bool
    mensaje: str
