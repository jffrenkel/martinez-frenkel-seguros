"""
Capa de integración con aseguradoras — patrón Adapter (DEC-003).

En Chile no existe una API estándar entre corredoras y aseguradoras: cada
compañía tiene su propio protocolo (o ninguno, y se cotiza por convenio).
Para que el core NO dependa de ninguna en particular, cada aseguradora se
implementa como un `InsurerConnector`. Agregar HDI, BICE, Sura, etc. = una
subclase nueva registrada en `REGISTRY`, sin tocar el router ni el modelo.

Los conectores de Fase 1 son SIMULADOS (cotización determinística a partir de
los datos), porque los convenios comerciales reales son trabajo de Fase 0/2.
Cuando exista la API real de una aseguradora, se reemplaza el cuerpo de
`cotizar()` de ESE conector y nada más cambia.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from .models import CotizacionRequest, Quote

UF_CLP = 39000  # Valor UF aproximado (en prod: feed diario del SII / mindicador).


class InsurerConnector(ABC):
    """Contrato único que toda aseguradora debe cumplir para entrar al cotizador."""

    nombre: str
    ramos: tuple[str, ...] = ("automotriz",)

    @abstractmethod
    def cotizar(self, req: CotizacionRequest) -> list[Quote]:
        """Devuelve 0..n planes para la solicitud. Nunca lanza: si falla, [] ."""
        ...

    def soporta(self, ramo: str) -> bool:
        return ramo in self.ramos


def _prima_base_automotriz(req: CotizacionRequest) -> int:
    """Heurística de prima mensual (CLP) para la demo: antigüedad + uso.

    Determinística para que la demo sea reproducible. La aseguradora real
    reemplaza esto con su tarificador.
    """
    veh = req.vehiculo
    if veh is None:
        return 28000
    antiguedad = max(0, 2026 - veh.anio)
    base = 22000 + antiguedad * 1400
    if veh.uso == "comercial":
        base = int(base * 1.35)
    return base


class DemoHDI(InsurerConnector):
    nombre = "HDI Seguros"

    def cotizar(self, req: CotizacionRequest) -> list[Quote]:
        if not self.soporta(req.ramo):
            return []
        base = _prima_base_automotriz(req)
        return [Quote(
            aseguradora=self.nombre, plan="Full Premium",
            prima_mensual_clp=base + 6000, prima_anual_clp=(base + 6000) * 12,
            deducible_uf=3.0,
            cobertura=["Daños a terceros", "Robo", "Daño propio", "Auto de reemplazo"],
        )]


class DemoConsorcio(InsurerConnector):
    nombre = "Consorcio"

    def cotizar(self, req: CotizacionRequest) -> list[Quote]:
        if not self.soporta(req.ramo):
            return []
        base = _prima_base_automotriz(req)
        return [Quote(
            aseguradora=self.nombre, plan="Equilibrado",
            prima_mensual_clp=base + 2500, prima_anual_clp=(base + 2500) * 12,
            deducible_uf=5.0,
            cobertura=["Daños a terceros", "Robo", "Daño propio"],
        )]


class DemoBice(InsurerConnector):
    nombre = "BICE Vida"
    ramos = ("automotriz", "vida")

    def cotizar(self, req: CotizacionRequest) -> list[Quote]:
        if not self.soporta(req.ramo):
            return []
        base = _prima_base_automotriz(req)
        return [Quote(
            aseguradora=self.nombre, plan="Esencial",
            prima_mensual_clp=base, prima_anual_clp=base * 12,
            deducible_uf=8.0,
            cobertura=["Daños a terceros", "Robo"],
        )]


# Registro de aseguradoras activas. Agregar una compañía = sumarla acá. -----
REGISTRY: list[InsurerConnector] = [DemoHDI(), DemoConsorcio(), DemoBice()]


def cotizar_todas(req: CotizacionRequest) -> list[Quote]:
    """Pide cotización a cada aseguradora del registro y agrega los resultados.

    Un conector que falle NO bota la cotización completa (aislamiento de fallos):
    se ignora y se devuelve lo que sí respondió, ordenado por prima mensual.
    """
    quotes: list[Quote] = []
    for connector in REGISTRY:
        try:
            quotes.extend(connector.cotizar(req))
        except Exception:  # noqa: BLE001 — un conector caído no frena al resto
            continue
    quotes.sort(key=lambda q: q.prima_mensual_clp)
    if quotes:
        quotes[0].destacado = True   # la más conveniente, marcada para la UI
    return quotes
