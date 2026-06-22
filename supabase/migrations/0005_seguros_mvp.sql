-- Martínez Frenkel Seguros Tech — Esquema MVP Fase 1 (cotizador + lead + asesoría).
-- Operación Génesis · vertical Seguros, independiente del producto AutoAgency.
--
-- Privacidad por diseño (Ley 21.719, DEC-005): estas tablas contienen datos
-- personales (RUT, contacto). Por eso:
--   * RLS habilitado y SIN políticas para `anon`/`authenticated` → el browser
--     NO puede leer ni escribir directamente. Todo entra por el backend con la
--     service role key (que bypassa RLS), que valida consentimiento y RUT antes.
--   * Se guarda el consentimiento explícito y su timestamp (base de licitud).
--   * Minimización: no se almacena la patente del vehículo en el lead.

-- ───────────────────────── Leads / cotizaciones ─────────────────────────

create table if not exists seguros_leads (
  id               uuid primary key default gen_random_uuid(),
  ramo             text not null default 'automotriz',     -- automotriz | hogar | vida
  rut              text not null,                          -- normalizado '12345678-9'
  nombre           text not null,
  email            text not null,
  telefono         text not null,
  comuna           text,
  origen           text not null default 'web',
  consent_datos    boolean not null,                       -- Ley 21.719: base de licitud
  consent_contacto boolean not null default true,
  n_quotes         int not null default 0,
  recomendacion    text,                                   -- evidencia deber de asesoría
  estado           text not null default 'nuevo',          -- nuevo | contactado | emitido | descartado
  created_at       timestamptz not null default now()
);

-- Búsqueda de duplicados por RUT (antifraude / dedupe de leads).
create index if not exists seguros_leads_rut_idx on seguros_leads (rut);
create index if not exists seguros_leads_estado_idx on seguros_leads (estado);

-- Bitácora de asesoría: registro inmutable de qué se recomendó (auditoría CMF).
create table if not exists seguros_asesoria_log (
  id            uuid primary key default gen_random_uuid(),
  lead_id       uuid references seguros_leads(id) on delete cascade,
  recomendacion text not null,
  motivo        text,
  advertencias  jsonb,
  created_at    timestamptz not null default now()
);

-- ───────────────────────── RLS: cerrado por defecto ─────────────────────────
-- Sin políticas declaradas, RLS niega TODO acceso desde claves públicas.
-- El backend (service role) es el único camino de escritura/lectura.

alter table seguros_leads        enable row level security;
alter table seguros_asesoria_log enable row level security;
