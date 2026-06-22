"""
Persistencia del módulo Seguros (best-effort, mismo patrón defensivo del proyecto).

Si Supabase no está configurado → no-op y todo vive en memoria (modo demo),
igual que db/supabase_client.py. El RUT y el contacto SOLO llegan acá desde el
backend (service role), nunca desde el browser (DEC-005, privacidad por diseño).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from . import db as sb   # cliente Supabase propio de Seguros

# Espejo en memoria para la demo (y para diagnóstico rápido).
LEADS: list[dict] = []


def guardar_lead(row: dict) -> str:
    """Inserta el lead + su cotización y devuelve el lead_id. No-op → solo memoria."""
    lead_id = row.get("id") or str(uuid.uuid4())
    row = {**row, "id": lead_id, "created_at": datetime.now(timezone.utc).isoformat()}
    LEADS.append(row)
    del LEADS[:-200]   # acota el buffer en memoria

    if sb.is_configured():
        try:
            sb.client().table("seguros_leads").insert(row).execute()
        except Exception:  # noqa: BLE001 — la captura del lead no debe romper la cotización
            pass
    return lead_id
