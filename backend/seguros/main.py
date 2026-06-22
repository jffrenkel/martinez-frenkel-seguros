"""
Entrypoint SOBERANO de Martínez Frenkel Seguros Tech.

App FastAPI propia, totalmente independiente de AutoAgency: no importa `app`,
`agents` ni `db` del otro proyecto. Se levanta sola:

    uvicorn seguros.main:app --port 8001

Comparte el repo por conveniencia, pero su motor, su WhatsApp, su cliente de
Supabase y su router son 100% propios.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .router import router as seguros_router

app = FastAPI(title="Martínez Frenkel Seguros Tech — API")

app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(seguros_router)


@app.get("/")
def root():
    return {"service": "Martínez Frenkel Seguros Tech", "ok": True, "docs": "/docs"}


@app.get("/health")
def health():
    return {"ok": True}
