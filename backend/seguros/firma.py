"""
Firma Electrónica Avanzada (FEA) — patrón Adapter.

⚠️ Precisión de Compliance (importante, no marketing):
   "Clave Única" autentica identidad ante el Estado, pero por sí sola NO es Firma
   Electrónica Avanzada en el sentido de la Ley 19.799. La FEA requiere un
   certificado emitido por una Entidad Acreditada (p.ej. Acepta, E-Sign, etc.).
   Por eso el flujo de firma se diseña como Adapter: podemos cerrar con FEA de un
   proveedor acreditado, o con firma electrónica simple + evidencia robusta
   (válida para muchos seguros masivos), sin reescribir el motor.

Cada firma emite evidencia sellada en la cadena de hashes (debida diligencia).
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from datetime import datetime, timezone

from .kyc import integrity


class FirmaProvider(ABC):
    nombre: str

    @abstractmethod
    def firmar(self, folio_documento: str, rut: str) -> dict:
        """Devuelve evidencia de firma (proveedor, sello temporal, hash). Puede lanzar."""
        ...

    def disponible(self) -> bool:
        return True


class AcceptaFEA(FirmaProvider):
    """Entidad acreditada para FEA real (a conectar en Fase 2)."""
    nombre = "accepta"

    def __init__(self):
        self._api_key = os.getenv("ACCEPTA_API_KEY", "")

    def disponible(self) -> bool:
        return bool(self._api_key)

    def firmar(self, folio_documento: str, rut: str) -> dict:
        if not self.disponible():
            raise RuntimeError("Accepta sin credenciales (ACCEPTA_API_KEY)")
        raise NotImplementedError("Conectar API real de FEA en Fase 2")


class DemoFirma(FirmaProvider):
    """Firma simulada para cerrar el flujo end-to-end sin proveedor real."""
    nombre = "demo"

    def firmar(self, folio_documento: str, rut: str) -> dict:
        evidencia = {
            "tipo": "simple_con_evidencia",
            "rut": rut, "folio_documento": folio_documento,
            "firmado_at": datetime.now(timezone.utc).isoformat(),
        }
        sello = integrity.ledger.append(evidencia)
        return {**evidencia, "proveedor": self.nombre,
                "folio_firma": sello["certificado_id"]}


def proveedor_firma() -> FirmaProvider:
    """Selección por entorno (FIRMA_PROVIDER). Default demo. Cae a demo si no hay creds."""
    elegido = os.getenv("FIRMA_PROVIDER", "demo")
    if elegido == "accepta":
        p = AcceptaFEA()
        if p.disponible():
            return p
    return DemoFirma()
