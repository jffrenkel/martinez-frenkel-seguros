"""
Modelos de datos del cotizador (Pydantic v2).

Contrato entre el frontend (wizard de 3 pasos) y el backend. El RUT y el
consentimiento son obligatorios desde el modelo: sin consentimiento explícito
no se procesa nada (Ley 21.719, base de licitud — DEC-005).
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

# Ramos habilitados en Fase 1. El MVP arranca con automotriz (DEC, roadmap F1).
Ramo = Literal["automotriz", "hogar", "vida"]


class Vehiculo(BaseModel):
    """Datos mínimos para cotizar un seguro automotriz."""
    marca: str = Field(min_length=1, max_length=40)
    modelo: str = Field(min_length=1, max_length=40)
    anio: int = Field(ge=1980, le=2027)
    patente: str | None = Field(default=None, max_length=8)
    uso: Literal["particular", "comercial"] = "particular"


class Contacto(BaseModel):
    """Datos de contacto del lead. El RUT se valida en el router antes de usarse."""
    nombre: str = Field(min_length=2, max_length=80)
    rut: str = Field(min_length=3, max_length=15)
    email: str = Field(min_length=5, max_length=120)   # validación liviana en el router
    telefono: str = Field(min_length=8, max_length=15)
    comuna: str = Field(min_length=2, max_length=60)


class Diagnostico(BaseModel):
    """Respuestas del diagnóstico conversacional (Asesor Boutique). Opcional:
    si no viene, el asesor asume 'equilibrio'."""
    prioridad: Literal["ahorro", "equilibrio", "proteccion"] = "equilibrio"
    uso_frecuencia: Literal["diario", "fin_de_semana"] = "diario"


class CotizacionRequest(BaseModel):
    """Entrada del wizard. consent_datos es la base de licitud (Ley 21.719)."""
    ramo: Ramo = "automotriz"
    contacto: Contacto
    vehiculo: Vehiculo | None = None
    diagnostico: Diagnostico = Field(default_factory=Diagnostico)
    consent_datos: bool = Field(
        description="Consentimiento explícito de tratamiento de datos (Ley 21.719).")
    consent_contacto: bool = Field(
        default=True,
        description="Acepta ser contactado por un asesor.")
    origen: str = Field(default="web", max_length=40)


# ───────────────────────── Pre-Flight / Shadow Broker ─────────────────────────

class Semaforo(str, Enum):
    verde = "verde"        # asegurable, dentro de norma
    amarillo = "amarillo"  # asegurable con condiciones / revisión recomendada
    rojo = "rojo"          # fuera de norma → escala a los socios, no se contrata


class Veredicto(BaseModel):
    """Resultado de la pre-suscripción en tiempo real."""
    semaforo: Semaforo
    asegurable: bool
    razones: list[str]
    reglas_aplicadas: list[str]


# ───────────────────────── Asesor Boutique (Regla de Tres) ─────────────────────────

class OpcionCurada(BaseModel):
    """Una de las 3 opciones curadas. No es 'precio: X', es valor explicado."""
    nivel: Literal["Esencial", "Recomendada", "Blindaje Total"]
    foco: Literal["Ahorro", "Equilibrio", "Protección"]
    aseguradora: str
    plan: str
    prima_mensual_clp: int
    prima_anual_clp: int
    deducible_uf: float
    beneficios: list[str]
    por_que_para_ti: str
    recomendada: bool = False


class Quote(BaseModel):
    """Una cotización de una aseguradora (la devuelve cada Adapter)."""
    aseguradora: str
    plan: str
    prima_mensual_clp: int
    prima_anual_clp: int
    deducible_uf: float
    cobertura: list[str]
    destacado: bool = False


class Asesoria(BaseModel):
    """Registro del deber de asesoría: qué se recomendó y por qué (DEC-005)."""
    recomendacion: str
    motivo: str
    advertencias: list[str]


class CotizacionResponse(BaseModel):
    lead_id: str
    ramo: Ramo
    rut_normalizado: str
    puede_emitir: bool             # gate CMF (DEC-001): en Fase 1 será False
    veredicto: Veredicto           # Shadow Broker: ¿es asegurable este riesgo?
    opciones: list[OpcionCurada]   # Regla de Tres (vacía si el riesgo es rojo)
    requiere_revision: bool        # caso rojo escalado a los socios
    asesoria: Asesoria
    mensaje_legal: str
