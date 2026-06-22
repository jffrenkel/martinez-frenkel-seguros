"""
Zero-Touch Data Entry — extracción automática de datos desde un documento.

El cliente sube una foto/PDF (permiso de circulación, cédula) y la IA extrae los
campos para rellenar el formulario por él: el usuario no escribe más de lo
necesario (Protocolo de Hiper-Velocidad).

Provider-agnóstico (patrón Adapter, como KYC y aseguradoras):
  - ClaudeVisionOCR → extracción real con Claude (visión). A conectar en Fase 2.
  - DemoOCR         → extracción simulada determinística para correr sin API.

Política Zero-Touch CON control: los campos por debajo de un umbral de confianza
se marcan en `faltantes` para que el cliente solo CONFIRME esos, no reescriba todo.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, Field

DocTipo = Literal["permiso_circulacion", "cedula"]
CONFIANZA_MIN = 0.75   # bajo esto, el campo requiere confirmación del usuario


class ExtraccionRequest(BaseModel):
    tipo: DocTipo = "permiso_circulacion"
    # En prod: referencia a la imagen subida (Supabase Storage), NUNCA el binario
    # crudo viajando por todos lados. Para la demo aceptamos una pista textual.
    documento_ref: str = Field(min_length=1, max_length=200)


class ExtraccionResult(BaseModel):
    proveedor: str
    tipo: DocTipo
    campos: dict          # {marca, modelo, anio, patente, ...}
    confianza: float      # confianza global 0..1
    faltantes: list[str]  # campos a confirmar por el usuario (baja confianza)


class OCRProvider(ABC):
    nombre: str

    @abstractmethod
    def extraer(self, req: ExtraccionRequest) -> tuple[dict, dict]:
        """Devuelve (campos, confianza_por_campo). Puede lanzar si el proveedor falla."""
        ...

    def disponible(self) -> bool:
        return True


class ClaudeVisionOCR(OCRProvider):
    """Extracción real con Claude (visión). Económico con un modelo rápido."""
    nombre = "claude-vision"
    modelo = "claude-haiku-4-5-20251001"   # rápido/barato para extracción

    def __init__(self):
        self._api_key = os.getenv("ANTHROPIC_API_KEY", "")

    def disponible(self) -> bool:
        return bool(self._api_key)

    def extraer(self, req: ExtraccionRequest) -> tuple[dict, dict]:
        if not self.disponible():
            raise RuntimeError("Claude sin credenciales (ANTHROPIC_API_KEY)")
        # En prod: cargar la imagen de Storage y pedir a Claude un JSON estricto
        # de los campos. Se conecta en Fase 2.
        raise NotImplementedError("Conectar Claude visión en Fase 2")


class DemoOCR(OCRProvider):
    """Extracción simulada para desarrollo. `documento_ref` puede forzar escenarios:
    'borroso' → baja confianza en algunos campos (→ pide confirmación)."""
    nombre = "demo"

    def extraer(self, req: ExtraccionRequest) -> tuple[dict, dict]:
        borroso = "borroso" in req.documento_ref.lower()
        if req.tipo == "cedula":
            campos = {"nombre": "Joseph Frenkel", "rut": "11.111.111-1"}
            conf = {"nombre": 0.96, "rut": 0.98}
        else:  # permiso de circulación
            campos = {"marca": "Toyota", "modelo": "Corolla",
                      "anio": 2020, "patente": "KXLR42"}
            conf = {"marca": 0.97, "modelo": 0.95, "anio": 0.93,
                    "patente": 0.58 if borroso else 0.91}
        return campos, conf


_ADAPTERS: dict[str, type[OCRProvider]] = {
    "claude-vision": ClaudeVisionOCR, "demo": DemoOCR,
}


def proveedor_ocr() -> OCRProvider:
    """Selecciona el proveedor por entorno (OCR_PROVIDER). Cae a demo si no hay creds."""
    elegido = os.getenv("OCR_PROVIDER", "demo")
    cls = _ADAPTERS.get(elegido)
    if cls:
        adapter = cls()
        if adapter.disponible():
            return adapter
    return DemoOCR()


def extraer(req: ExtraccionRequest) -> ExtraccionResult:
    """Extrae los campos del documento y marca los de baja confianza para confirmar."""
    proveedor = proveedor_ocr()
    try:
        campos, conf = proveedor.extraer(req)
    except Exception:  # noqa: BLE001 — proveedor caído → degradar a extracción vacía
        return ExtraccionResult(proveedor=proveedor.nombre, tipo=req.tipo,
                                campos={}, confianza=0.0,
                                faltantes=["No pudimos leer el documento. Ingresa los datos a mano."])

    faltantes = [k for k, c in conf.items() if c < CONFIANZA_MIN]
    confianza_global = round(min(conf.values()), 2) if conf else 0.0
    return ExtraccionResult(proveedor=proveedor.nombre, tipo=req.tipo,
                            campos=campos, confianza=confianza_global,
                            faltantes=faltantes)
