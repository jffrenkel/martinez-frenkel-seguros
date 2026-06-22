# PROYECTO SEGUROS IA — Martínez Frenkel Seguros

Este módulo se **separó** del proyecto "AutoAgency AI" (PROYECTO MULTI AGENTE Y
PÁGINA WEB) el 2026-06-21 para que ambos proyectos no se mezclen. Nada se perdió:
los archivos se movieron tal cual, conservando su estructura.

## Qué hay aquí

- `backend/seguros/` — módulo FastAPI **autocontenido** (tiene su propio cliente
  Supabase en `db.py`, su propio WhatsApp y notificaciones). No depende de
  AutoAgency: sus imports son todos internos (`from ..`).
  - App principal: `seguros.main:app`. KYC en `seguros/kyc/`.
- `frontend/app/seguros/page.tsx` — la página `/seguros` (ruta Next.js). Para
  correrla necesita un proyecto Next propio (scaffold aparte).
- `supabase/migrations/0005_seguros_mvp.sql`, `0006_kyc.sql` — esquema de Seguros.

## Cómo correr el backend de Seguros

Desde la carpeta `backend/` de este proyecto:

```bash
uvicorn seguros.main:app --reload --port 8001
```

> Nota: se movió desde AutoAgency porque era un proyecto distinto (la corredora
> Martínez Frenkel, "Operación Génesis"), no parte de la agencia de marketing.
