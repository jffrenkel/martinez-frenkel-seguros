"""
Cliente Supabase PROPIO del módulo Seguros (soberano: no usa la infra de AutoAgency).

Mismo patrón defensivo: sin credenciales → `is_configured()` False y todo corre en
memoria (demo). Lee variables de entorno genéricas de Supabase (no específicas de
ningún otro proyecto). El backend usa la service role key y SIEMPRE entra por aquí,
nunca desde el browser.
"""

from __future__ import annotations

import os
from functools import lru_cache

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = (
    os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    or os.getenv("SUPABASE_SECRET_KEY", "")
)


def is_configured() -> bool:
    return bool(SUPABASE_URL and SUPABASE_SERVICE_KEY)


@lru_cache(maxsize=1)
def client():
    if not is_configured():
        raise RuntimeError("Supabase no configurado (SUPABASE_URL + SERVICE_ROLE_KEY).")
    from supabase import create_client   # import perezoso
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
