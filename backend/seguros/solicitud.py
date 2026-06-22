"""
Auto-Documentación — generación instantánea de la "Solicitud de Seguro".

Muchas corredoras esperan a que la aseguradora les devuelva el PDF: ese es el
cuello de botella. Nosotros generamos el borrador oficial desde el segundo uno,
listo para firma. El corredor solo lo envía y obtiene la emisión.

Cada solicitud queda sellada con un Hash de Integridad (misma cadena forense del
KYC, reutilizada), así el documento es inmutable y auditable: si alguien cambia un
campo, el hash deja de cuadrar.
"""

from __future__ import annotations

import html
from datetime import datetime, timezone

from .kyc import integrity
from .models import Contacto, OpcionCurada, Vehiculo


def generar(contacto: Contacto, vehiculo: Vehiculo | None,
            opcion: OpcionCurada, lead_id: str) -> dict:
    """Arma la solicitud (datos + HTML listo para firma) y la sella en la cadena."""
    emitido_at = datetime.now(timezone.utc).isoformat()
    datos = {
        "lead_id": lead_id,
        "asegurado": {"nombre": contacto.nombre, "rut": contacto.rut,
                      "email": contacto.email, "telefono": contacto.telefono,
                      "comuna": contacto.comuna},
        "vehiculo": vehiculo.model_dump() if vehiculo else None,
        "plan": {"aseguradora": opcion.aseguradora, "plan": opcion.plan,
                 "nivel": opcion.nivel, "prima_mensual_clp": opcion.prima_mensual_clp,
                 "prima_anual_clp": opcion.prima_anual_clp,
                 "deducible_uf": opcion.deducible_uf},
        "emitido_at": emitido_at,
    }
    sello = integrity.ledger.append(datos)
    datos["folio_integridad"] = sello["certificado_id"]
    datos["html"] = _render_html(datos, sello["certificado_id"])
    return datos


def _render_html(d: dict, folio: str) -> str:
    a = d["asegurado"]
    v = d["vehiculo"]
    p = d["plan"]
    e = html.escape
    veh_html = (f"{e(v['marca'])} {e(v['modelo'])} {v['anio']} · uso {e(v['uso'])}"
                if v else "—")
    fecha = d["emitido_at"][:10]
    prima = f"{p['prima_mensual_clp']:,}".replace(",", ".")
    return f"""<!doctype html><html lang="es"><meta charset="utf-8">
<article style="font-family:system-ui;max-width:680px;margin:auto;color:#0f172a">
  <h1 style="border-bottom:2px solid #0f172a;padding-bottom:8px">Solicitud de Seguro</h1>
  <p><strong>Martínez Frenkel Seguros Tech</strong> — Corredora de Seguros · {e(fecha)}</p>

  <h3>1. Datos del Asegurado</h3>
  <p>{e(a['nombre'])} · RUT {e(a['rut'])}<br>
     {e(a['email'])} · {e(a['telefono'])} · {e(a['comuna'])}</p>

  <h3>2. Riesgo a Asegurar</h3>
  <p>{veh_html}</p>

  <h3>3. Plan Solicitado</h3>
  <p>{e(p['aseguradora'])} — {e(p['plan'])} (nivel {e(p['nivel'])})<br>
     Prima: ${prima} CLP/mes · Deducible {p['deducible_uf']} UF</p>

  <h3>4. Declaraciones</h3>
  <p>El solicitante declara que la información es veraz y autoriza la consulta de
     sus antecedentes para la suscripción del riesgo, conforme a la normativa CMF
     y a la Ley 21.719 de Protección de Datos.</p>

  <h3>5. Firma</h3>
  <p>Pendiente de Firma Electrónica Avanzada (Clave Única).</p>

  <hr>
  <p style="font-size:12px;color:#64748b">
     Folio de Integridad (SHA-256): {e(folio)}<br>
     Documento generado automáticamente. Cualquier alteración invalida el folio.</p>
</article></html>"""
