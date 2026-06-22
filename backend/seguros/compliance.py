"""
Cumplimiento normativo (Estratega Legal & Compliance).

Dos blindajes que NO dependen de que un desarrollador "se acuerde":

1. Gate CMF (DEC-001): mientras la corredora no esté inscrita en el Registro de
   Corredores de la CMF, `puede_emitir()` es False y el sistema solo cotiza y
   captura el lead. La emisión de pólizas queda físicamente apagada.

2. Deber de asesoría (DFL 251 — DEC-005): toda cotización genera un registro de
   qué se recomendó y por qué. La asesoría no es opcional para un corredor; aquí
   queda como evidencia auditable.

El flag se controla por entorno (CMF_REGISTRADA=1) para que encender la emisión
sea una decisión explícita de negocio, no un cambio de código.

⚠️ Esto es arquitectura de cumplimiento, no asesoría legal. El flujo final debe
   ser validado por un abogado regulatorio antes de operar (DEC-007).
"""

from __future__ import annotations

import os

from .models import Asesoria, CotizacionRequest, Quote

MENSAJE_FASE_1 = (
    "Esta es una cotización referencial. Martínez Frenkel Seguros Tech está en "
    "proceso de inscripción ante la CMF; la contratación de tu póliza la "
    "completará un asesor humano una vez habilitada la emisión. No se realiza "
    "ningún cobro en esta etapa."
)

MENSAJE_HABILITADO = (
    "Cotización válida. Un asesor confirmará los datos y coberturas antes de "
    "emitir la póliza. Tienes derecho a recibir asesoría sobre la opción más "
    "adecuada a tu perfil (DFL 251)."
)


def puede_emitir() -> bool:
    """True solo si la corredora declara estar inscrita en la CMF (DEC-001)."""
    return os.getenv("CMF_REGISTRADA", "0") == "1"


def mensaje_legal() -> str:
    return MENSAJE_HABILITADO if puede_emitir() else MENSAJE_FASE_1


def construir_asesoria(req: CotizacionRequest, quotes: list[Quote]) -> Asesoria:
    """Arma la recomendación (deber de asesoría). Sin quotes, recomienda contacto."""
    advertencias: list[str] = [
        "La prima definitiva depende de la inspección y los datos validados.",
        "Compara el deducible: una prima más baja suele implicar mayor deducible.",
    ]
    if not req.contacto.comuna:
        advertencias.append("La comuna afecta el riesgo y la prima final.")

    if not quotes:
        return Asesoria(
            recomendacion="Te contactará un asesor para cotizar a tu medida.",
            motivo="No hay planes automáticos para los datos ingresados.",
            advertencias=advertencias,
        )

    mejor = quotes[0]
    veh = req.vehiculo
    contexto = f"tu {veh.marca} {veh.modelo} {veh.anio}" if veh else "tu perfil"
    prima = f"{mejor.prima_mensual_clp:,}".replace(",", ".")   # 30400 -> "30.400"
    return Asesoria(
        recomendacion=(
            f"Para {contexto}, la opción más conveniente por costo es "
            f"{mejor.aseguradora} — plan {mejor.plan} (${prima} CLP/mes)."
        ),
        motivo=(
            "Es la prima mensual más baja entre las aseguradoras consultadas, "
            "manteniendo cobertura de daños a terceros y robo."
        ),
        advertencias=advertencias,
    )
