"""
Omnicanalidad WhatsApp-Native (el correo es solo respaldo).

En Chile el WhatsApp se lee en minutos y el email en días: todo el flujo operativo
(alertas de caso rojo, links de validación, solicitudes de firma) se dispara por
WhatsApp con botón de acción. Reutiliza la infraestructura del proyecto
(app.whatsapp.WhatsAppClient) en vez de reinventarla.

Sync y best-effort: en modo demo imprime el payload; en prod envía de verdad.
Nunca lanza: una notificación caída jamás debe romper el flujo del cliente.
"""

from __future__ import annotations

import asyncio

# Teléfonos de los socios (panel de excepciones). En prod: tabla `socios`.
SOCIOS = {
    "joseph": "56900000001",
    "cunado": "56900000002",
}

# Bitácora en memoria para el panel de socios (demo / diagnóstico).
PANEL_EXCEPCIONES: list[dict] = []


def _enviar(coro) -> None:
    """Ejecuta un envío async desde contexto sync, best-effort."""
    try:
        asyncio.run(coro)
    except Exception:  # noqa: BLE001 — degradar a silencio, nunca romper el flujo
        pass


def _client():
    from .whatsapp import WhatsAppClient   # cliente WhatsApp propio de Seguros
    return WhatsAppClient()


def escalar_caso_rojo(resumen: str, rut: str, razones: list[str]) -> None:
    """Caso fuera de norma → al panel de los socios (Joseph y el cuñado) por WhatsApp."""
    PANEL_EXCEPCIONES.append({"rut": rut, "resumen": resumen, "razones": razones})
    del PANEL_EXCEPCIONES[:-200]
    texto = (f"🔴 CASO ROJO — revisión de socios\n{resumen}\nRUT: {rut}\n"
             + "\n".join(f"• {r}" for r in razones))
    for tel in SOCIOS.values():
        _enviar(_client().send_text(tel, texto))


def solicitar_firma(telefono: str, url_firma: str, resumen: str) -> None:
    """Dispara al cliente el link de Firma Electrónica Avanzada por WhatsApp."""
    _enviar(_client().send_text(
        telefono, f"✍️ {resumen}\nFirma tu póliza con Clave Única aquí: {url_firma}"))


def enviar_link_validacion(telefono: str, url: str) -> None:
    """Verificación remota (asegurado de terceros) vía enlace por WhatsApp."""
    _enviar(_client().send_text(
        telefono, f"🔐 Valida tu identidad en 90 segundos: {url}"))


def avisar_revision_kyc(rut: str, motivo: str) -> None:
    """KYC inconcluso/caído → avisa al agente humano (socios) por WhatsApp."""
    texto = (f"🕵️ Verificación KYC para revisión manual.\nRUT: {rut}\n"
             f"Motivo: {motivo}\nEl cliente ya quedó avisado de que lo contactaremos.")
    for tel in SOCIOS.values():
        _enviar(_client().send_text(tel, texto))
