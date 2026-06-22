"""
Asesor Boutique — la "Regla de Tres" (Selector Curado).

Filosofía: el cliente no quiere una lista larga ni un meta-buscador; quiere que un
asesor senior le diga qué es lo correcto. Este módulo toma las cotizaciones crudas
de las aseguradoras (adapters.py) y las cura en EXACTAMENTE 3 opciones:

  Esencial      → la más económica que cumple lo mínimo (foco: Ahorro).
  Recomendada   → mejor relación costo-beneficio (la que el experto sugiere).
  Blindaje Total→ cobertura premium, sin sorpresas (foco: Protección).

Cada opción no dice "precio: X"; dice "por X al mes obtienes Y", y trae un
'por qué es para ti' conectado a lo que el cliente respondió en el diagnóstico.
La opción 'Recomendada' se ajusta según la prioridad declarada.
"""

from __future__ import annotations

from .models import Diagnostico, OpcionCurada, Quote


def _valor_score(q: Quote) -> float:
    """Heurística costo-beneficio: más cobertura y menos deducible por peso pagado."""
    return (len(q.cobertura) * 10 - q.deducible_uf) / max(q.prima_mensual_clp, 1) * 1000


def _beneficios(q: Quote, nivel: str) -> list[str]:
    base = list(q.cobertura)
    if nivel == "Esencial":
        return base + ["Cumple el mínimo legal y te deja tranquilo ante terceros"]
    if nivel == "Blindaje Total":
        return base + ["Deducible bajo: pagas poco de tu bolsillo ante un siniestro grave",
                       "Pensado para que NUNCA tengas una sorpresa"]
    return base + ["El punto dulce: buena cobertura sin pagar de más"]


def _por_que(nivel: str, q: Quote, diag: Diagnostico) -> str:
    prima = f"{q.prima_mensual_clp:,}".replace(",", ".")
    uso = "lo usas a diario" if diag.uso_frecuencia == "diario" else "lo usas los fines de semana"
    if nivel == "Esencial":
        return (f"Por ${prima} al mes proteges tu responsabilidad ante terceros. "
                f"Si tu prioridad es el ahorro y {uso} con cuidado, es un buen piso.")
    if nivel == "Blindaje Total":
        return (f"Por ${prima} al mes te cubre incluso el daño propio con deducible "
                f"bajo, algo clave si {uso} y no quieres sorpresas ante un choque grave.")
    return (f"Por ${prima} al mes obtienes la mejor relación costo-beneficio. "
            f"Como {uso}, te recomiendo este equilibrio: proteges lo importante "
            f"sin pagar de más.")


def curar(quotes: list[Quote], diag: Diagnostico) -> list[OpcionCurada]:
    """Devuelve 3 opciones curadas. Si hay menos de 3 cotizaciones, repite criterios
    de forma segura (nunca falla por falta de datos)."""
    if not quotes:
        return []

    # Selección garantizando 3 planes DISTINTOS cuando hay variedad (≥3 cotizaciones).
    esencial = min(quotes, key=lambda q: q.prima_mensual_clp)        # más barata
    blindaje = next(                                                 # menor deducible, ≠ esencial
        (q for q in sorted(quotes, key=lambda q: (q.deducible_uf, q.prima_mensual_clp))
         if q is not esencial), esencial)
    recomendada = next(                                              # mejor valor, ≠ a las otras dos
        (q for q in sorted(quotes, key=_valor_score, reverse=True)
         if q is not esencial and q is not blindaje), None)
    if recomendada is None:   # con <3 cotizaciones, degradar sin romper
        recomendada = next((q for q in sorted(quotes, key=_valor_score, reverse=True)
                            if q is not esencial), esencial)

    # La prioridad del diagnóstico decide cuál marcamos como 'la recomendada'.
    destino = {"ahorro": esencial, "proteccion": blindaje}.get(
        diag.prioridad, recomendada)

    def opcion(nivel, foco, q) -> OpcionCurada:
        return OpcionCurada(
            nivel=nivel, foco=foco, aseguradora=q.aseguradora, plan=q.plan,
            prima_mensual_clp=q.prima_mensual_clp, prima_anual_clp=q.prima_anual_clp,
            deducible_uf=q.deducible_uf, beneficios=_beneficios(q, nivel),
            por_que_para_ti=_por_que(nivel, q, diag), recomendada=(q is destino))

    return [
        opcion("Esencial", "Ahorro", esencial),
        opcion("Recomendada", "Equilibrio", recomendada),
        opcion("Blindaje Total", "Protección", blindaje),
    ]
