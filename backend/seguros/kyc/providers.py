"""
Proveedores de verificación de identidad — patrón Adapter.

En Chile, el Registro Civil NO expone una API pública: la consulta legítima a sus
bases (validez de cédula, foto, vigencia) se hace a través de proveedores KYC que
SÍ tienen los contratos para hacerlo. Nosotros no nos casamos con ninguno: cada
proveedor es un `KYCProvider`. Cambiar/agregar proveedor = una subclase nueva.

Conectores incluidos:
  - TocAdapter      → Toc.app (chileno, fuerte validación contra Registro Civil).
  - TruoraAdapter   → Truora (LATAM, API-first, económico para volumen).
  - DemoKYC         → simulación determinística para correr sin credenciales.

La CADENA de proveedores (primario → secundario) se define por entorno. Si el
primario lanza o queda inconcluso, el service prueba el siguiente; si todos fallan,
escala al humano. Así la "Selección de Proveedor" es una decisión de configuración,
no de código.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

from .models import Decision, VerificationRequest, VerificationResult


class KYCProvider(ABC):
    nombre: str

    @abstractmethod
    def verify(self, req: VerificationRequest) -> VerificationResult:
        """Verifica identidad. Puede lanzar si el proveedor está caído (→ fallback)."""
        ...

    def disponible(self) -> bool:
        """¿Tiene credenciales para operar? Si no, el service lo salta."""
        return True


class TocAdapter(KYCProvider):
    """Toc.app — lectura de cédula + liveness, validación contra Registro Civil."""
    nombre = "toc"

    def __init__(self):
        self._api_key = os.getenv("TOC_API_KEY", "")

    def disponible(self) -> bool:
        return bool(self._api_key)

    def verify(self, req: VerificationRequest) -> VerificationResult:
        if not self.disponible():
            raise RuntimeError("Toc sin credenciales (TOC_API_KEY)")
        # En prod: POST a la API de Toc con req.sesion_proveedor; mapear su respuesta.
        # import httpx; ... → VerificationResult(...)
        raise NotImplementedError("Conectar API real de Toc en Fase 2")


class TruoraAdapter(KYCProvider):
    """Truora — verificación de identidad LATAM, API-first."""
    nombre = "truora"

    def __init__(self):
        self._api_key = os.getenv("TRUORA_API_KEY", "")

    def disponible(self) -> bool:
        return bool(self._api_key)

    def verify(self, req: VerificationRequest) -> VerificationResult:
        if not self.disponible():
            raise RuntimeError("Truora sin credenciales (TRUORA_API_KEY)")
        raise NotImplementedError("Conectar API real de Truora en Fase 2")


class DemoKYC(KYCProvider):
    """Simulación determinística para desarrollo (sin proveedor real conectado).

    `demo_hint` permite forzar escenarios en testing:
      'caido'      → lanza (simula proveedor offline → prueba fallback)
      'inconcluso' → liveness bajo (→ prueba escalamiento a humano)
      'fraude'     → documento inválido (→ rechazo)
    """
    nombre = "demo"

    def verify(self, req: VerificationRequest) -> VerificationResult:
        hint = (req.demo_hint or "").lower()
        if hint == "caido":
            raise RuntimeError("Proveedor demo simulado caído")
        if hint == "fraude":
            return VerificationResult(
                proveedor=self.nombre, decision=Decision.rechazado,
                documento_valido=False, liveness_score=0.41, face_match_score=0.30,
                proveedor_tx_id=f"demo-{req.rut}", motivo="Documento no autenticado")
        if hint == "inconcluso":
            return VerificationResult(
                proveedor=self.nombre, decision=Decision.inconcluso,
                documento_valido=True, liveness_score=0.62, face_match_score=0.71,
                proveedor_tx_id=f"demo-{req.rut}", motivo="Liveness por debajo del umbral")
        return VerificationResult(
            proveedor=self.nombre, decision=Decision.aprobado,
            documento_valido=True, liveness_score=0.97, face_match_score=0.95,
            proveedor_tx_id=f"demo-{req.rut}")


# Catálogo de adaptadores conocidos.
_ADAPTERS: dict[str, type[KYCProvider]] = {
    "toc": TocAdapter, "truora": TruoraAdapter, "demo": DemoKYC,
}


def cadena_proveedores() -> list[KYCProvider]:
    """Orden de intento primario→fallback, desde KYC_PROVIDERS (csv). Default: demo.

    Filtra los que no tengan credenciales (disponible()=False) para no perder un
    intento en un proveedor que de todas formas iba a fallar.
    """
    spec = os.getenv("KYC_PROVIDERS", "demo")
    cadena: list[KYCProvider] = []
    for nombre in (s.strip() for s in spec.split(",") if s.strip()):
        adapter_cls = _ADAPTERS.get(nombre)
        if not adapter_cls:
            continue
        adapter = adapter_cls()
        if adapter.disponible():
            cadena.append(adapter)
    return cadena or [DemoKYC()]   # nunca dejar la cadena vacía
