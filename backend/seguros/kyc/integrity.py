"""
Certificado de Integridad — cadena de hashes auditable (Trazabilidad Forense).

Cada verificación produce un registro cuyo hash depende del hash del registro
anterior:

    payload_hash   = sha256( json_canónico(hechos_verificados) )
    certificado_id = sha256( prev_hash + payload_hash )

Propiedades que esto le da a una inspección de la CMF:
  - Inmutabilidad: si alguien edita un solo campo del registro, su payload_hash
    cambia y el certificado_id deja de cuadrar → manipulación detectable.
  - No-borrado / orden: como cada certificado encadena con el anterior, eliminar
    o reordenar un registro rompe la cadena de los siguientes.
  - Recomputable: el auditor toma el payload guardado, recalcula el hash y verifica
    que coincide con el certificado emitido. No requiere confiar en nosotros.

No usamos blockchain (sobre-ingeniería y costo para el MVP — el Gerente lo vetó):
una cadena de hashes en una tabla append-only logra el mismo objetivo forense.
En prod, el `last_hash` se siembra desde el último registro de la BD al iniciar.
"""

from __future__ import annotations

import hashlib
import json

GENESIS = "0" * 64   # hash semilla de la cadena


def canonical_json(payload: dict) -> str:
    """JSON determinístico: claves ordenadas, sin espacios. Misma entrada → mismo hash."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _sha256(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def payload_hash(payload: dict) -> str:
    return _sha256(canonical_json(payload))


def record_hash(prev_hash: str, p_hash: str) -> str:
    return _sha256(prev_hash + p_hash)


class IntegrityLedger:
    """Lleva el último hash de la cadena y emite el siguiente certificado."""

    def __init__(self, last_hash: str = GENESIS):
        self._last = last_hash

    def append(self, payload: dict) -> dict:
        p_hash = payload_hash(payload)
        prev = self._last
        cert = record_hash(prev, p_hash)
        self._last = cert
        return {"payload_hash": p_hash, "prev_hash": prev, "certificado_id": cert}


def verificar_certificado(payload: dict, prev_hash: str, certificado_id: str) -> bool:
    """Recomputa el hash del registro y confirma que no fue manipulado (uso del auditor)."""
    return record_hash(prev_hash, payload_hash(payload)) == certificado_id


# Cadena global del proceso. En prod se siembra desde la BD al boot.
ledger = IntegrityLedger()
