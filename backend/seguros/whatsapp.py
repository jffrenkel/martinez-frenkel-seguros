"""
Cliente WhatsApp PROPIO del módulo Seguros (soberano, WhatsApp-Native).

No reutiliza la infraestructura de AutoAgency: Seguros tiene su propio canal. Es
demo-safe: sin credenciales (o DEMO_MODE=1) imprime el payload en consola en vez de
enviar, así nunca falla en desarrollo ni intenta golpear la API con token vacío.
"""

from __future__ import annotations

import json
import os

DEMO = os.getenv("DEMO_MODE", "1") == "1"
WA_GRAPH_URL = os.getenv("WA_GRAPH_URL", "https://graph.facebook.com/v21.0")
WA_PHONE_NUMBER_ID = os.getenv("WA_PHONE_NUMBER_ID", "")
WA_ACCESS_TOKEN = os.getenv("WA_ACCESS_TOKEN", "")


class WhatsAppClient:
    async def _post(self, payload: dict) -> dict:
        if DEMO or not WA_ACCESS_TOKEN:
            print(f"\n[Seguros WhatsApp DEMO] {json.dumps(payload, ensure_ascii=False)}")
            return {"demo": True}
        import httpx  # import perezoso (solo si se envía de verdad)
        url = f"{WA_GRAPH_URL}/{WA_PHONE_NUMBER_ID}/messages"
        headers = {"Authorization": f"Bearer {WA_ACCESS_TOKEN}"}
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.post(url, json=payload, headers=headers)
            return {"status": r.status_code}

    async def send_text(self, to: str, text: str) -> dict:
        return await self._post({"messaging_product": "whatsapp", "to": to,
                                 "type": "text", "text": {"body": text}})

    async def send_button(self, to: str, body: str,
                          buttons: list[tuple[str, str]]) -> dict:
        """Mensaje interactivo con botón de acción (id, título)."""
        return await self._post({
            "messaging_product": "whatsapp", "to": to, "type": "interactive",
            "interactive": {"type": "button", "body": {"text": body},
                            "action": {"buttons": [
                                {"type": "reply", "reply": {"id": i, "title": t}}
                                for i, t in buttons]}}})
