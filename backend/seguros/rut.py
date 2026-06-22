"""
Validación y normalización de RUT chileno (Ingeniero de Datos — antifraude DEC-004).

El RUT es la llave de identidad en Chile y un dato personal sensible bajo la
Ley 21.719: se valida con el dígito verificador (módulo 11) ANTES de tocar
cualquier base o adaptador de aseguradora, y se normaliza a un formato único
para deduplicar leads y evitar fraude por variantes de escritura.

Importante: validar el dígito verificador prueba que el RUT está bien formado,
NO que la persona existe ni que consiente. La verificación de identidad real es
ClaveÚnica + KYC en una fase posterior (DEC-004).
"""

from __future__ import annotations

import re

_NON_ALNUM = re.compile(r"[^0-9kK]")


def _digito_verificador(cuerpo: int) -> str:
    """Calcula el DV de un RUT por módulo 11 (serie de multiplicadores 2..7)."""
    suma = 0
    multiplicador = 2
    for digito in reversed(str(cuerpo)):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def normalizar(rut: str) -> str:
    """Deja el RUT como '12345678-9' (cuerpo-DV, DV en mayúscula). Sin validar."""
    limpio = _NON_ALNUM.sub("", rut or "").upper()
    if len(limpio) < 2:
        return limpio
    return f"{limpio[:-1]}-{limpio[-1]}"


def es_valido(rut: str) -> bool:
    """True si el RUT está bien formado y su dígito verificador cuadra."""
    limpio = _NON_ALNUM.sub("", rut or "").upper()
    if len(limpio) < 2:
        return False
    cuerpo, dv = limpio[:-1], limpio[-1]
    if not cuerpo.isdigit():
        return False
    return _digito_verificador(int(cuerpo)) == dv


def formatear_humano(rut: str) -> str:
    """Formato con puntos para mostrar al usuario: '12.345.678-9'."""
    normal = normalizar(rut)
    if "-" not in normal:  # noqa: F821 — guardclause defensiva
        return normal
    cuerpo, dv = normal.split("-")
    con_puntos = f"{int(cuerpo):,}".replace(",", ".")
    return f"{con_puntos}-{dv}"
