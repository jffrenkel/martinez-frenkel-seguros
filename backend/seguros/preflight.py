"""
Pre-Flight Engine — el "Corredor en la Sombra" (Shadow Broker).

Ejecuta la pre-suscripción EN PARALELO mientras el cliente ingresa datos, para
avisarle en tiempo real si su riesgo NO es asegurable, en vez de dejar que
contrate y lo rechacen días después. Es lógica de negocio propietaria (no hay
SaaS que la haga): vive acá y es 100% nuestra.

Devuelve un semáforo:
  verde    → dentro de norma, se cotiza normal.
  amarillo → asegurable con condiciones (prima recargada / revisión sugerida).
  rojo     → fuera de norma → se escala a los socios; NO se ofrece contratación.

Las reglas son explícitas y versionables. Cambiar el apetito de riesgo = editar
esta tabla, sin tocar el motor. Combina suscripción técnica + screening UAF/AML.
"""

from __future__ import annotations

from datetime import datetime

from . import aml
from .models import CotizacionRequest, Semaforo, Veredicto

ANIO_ACTUAL = datetime.now().year
ANTIGUEDAD_MAX_ASEGURABLE = 30   # > 30 años: fuera de norma para auto particular
ANTIGUEDAD_RECARGO = 18          # 18–30 años: asegurable con recargo (amarillo)


def evaluar(req: CotizacionRequest) -> Veredicto:
    razones: list[str] = []
    reglas: list[str] = []
    semaforo = Semaforo.verde

    def subir_a(nuevo: Semaforo, razon: str, regla: str) -> None:
        nonlocal semaforo
        # rojo > amarillo > verde; solo se sube de severidad, nunca se baja.
        orden = {Semaforo.verde: 0, Semaforo.amarillo: 1, Semaforo.rojo: 2}
        if orden[nuevo] > orden[semaforo]:
            semaforo = nuevo
        razones.append(razon)
        reglas.append(regla)

    veh = req.vehiculo
    if veh is not None:
        reglas.append("R-AUTO")
        antiguedad = ANIO_ACTUAL - veh.anio

        if veh.anio > ANIO_ACTUAL + 1:
            subir_a(Semaforo.rojo, "El año del vehículo es inválido.", "R-AUTO-ANIO")
        elif antiguedad > ANTIGUEDAD_MAX_ASEGURABLE:
            subir_a(Semaforo.rojo,
                    f"Vehículo de {antiguedad} años: supera el máximo asegurable "
                    f"({ANTIGUEDAD_MAX_ASEGURABLE} años).", "R-AUTO-ANTIG-MAX")
        elif antiguedad >= ANTIGUEDAD_RECARGO:
            subir_a(Semaforo.amarillo,
                    f"Vehículo de {antiguedad} años: asegurable con prima recargada.",
                    "R-AUTO-ANTIG-RECARGO")

        if veh.uso == "comercial":
            subir_a(Semaforo.amarillo,
                    "Uso comercial: requiere evaluación de uso y kilometraje.",
                    "R-AUTO-USO-COMERCIAL")

    # Screening UAF/AML (PEP, sanciones). Un match es siempre rojo (no negociable).
    aml_v = aml.screen(req.contacto.rut, req.contacto.nombre)
    if not aml_v.limpio:
        subir_a(Semaforo.rojo,
                f"Alerta UAF: {aml_v.motivo}. Requiere debida diligencia reforzada.",
                "R-UAF-SCREENING")

    if semaforo == Semaforo.verde and not razones:
        razones.append("Riesgo dentro de norma. Asegurable sin observaciones.")

    return Veredicto(
        semaforo=semaforo,
        asegurable=(semaforo != Semaforo.rojo),
        razones=razones,
        reglas_aplicadas=reglas,
    )
