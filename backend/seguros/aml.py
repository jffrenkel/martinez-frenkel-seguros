"""
Screening UAF / AML — Prevención de Lavado de Activos (corredora = sujeto obligado).

Una corredora de seguros en Chile es sujeto obligado ante la UAF (Ley 19.913):
debe identificar al cliente, detectar Personas Expuestas Políticamente (PEP) y
operaciones sospechosas, y reportar (ROS). Este módulo hace el screening básico
contra listas de PEP / sanciones.

En Fase 1 las listas son stubs en memoria. En prod se reemplaza `screen()` por la
consulta a un proveedor (Truora, World-Check, listas OFAC/ONU/UAF) — mismo patrón
Adapter: cambiar la fuente sin tocar al que la consume (preflight.py).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import rut as rut_mod

# Stubs de demo. En prod: feeds OFAC/ONU + nómina PEP + base interna de ROS.
# (RUTs placeholder, no reales — solo para ejercitar el flujo rojo en testing.)
_PEP_RUTS: set[str] = {"22222222-2"}      # ejemplo (PEP)
_SANCIONADOS_RUTS: set[str] = {"33333333-3"}  # ejemplo (lista de sanciones)


@dataclass(frozen=True)
class AMLVeredicto:
    limpio: bool
    motivo: str | None = None
    categoria: str | None = None   # pep | sancion | None


def screen(rut: str, nombre: str = "") -> AMLVeredicto:
    """Devuelve si el cliente pasa el screening. Match → no limpio (caso rojo)."""
    norm = rut_mod.normalizar(rut)
    if norm in _SANCIONADOS_RUTS:
        return AMLVeredicto(False, "RUT en lista de sanciones", "sancion")
    if norm in _PEP_RUTS:
        return AMLVeredicto(False, "Persona Expuesta Políticamente (PEP)", "pep")
    return AMLVeredicto(True)
