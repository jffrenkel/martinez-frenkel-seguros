-- Martínez Frenkel Seguros Tech — KYC & Trazabilidad Forense (Fase 1.5).
--
-- Cumplimiento (CTO + Compliance):
--   * NO se almacenan datos biométricos (selfie, imagen de cédula). Eso lo retiene
--     el proveedor certificado (encargado de datos, Ley 21.719). Aquí solo viven
--     el resultado, los scores y el hash del Certificado de Integridad.
--   * `seguros_kyc_verificaciones` es APPEND-ONLY y encadenada por hash: un trigger
--     bloquea UPDATE/DELETE para que el registro sea inmutable ante la CMF.
--   * RLS cerrado: solo el backend (service role) escribe/lee. El browser jamás.

-- ─────────────────── Verificaciones (cadena de hashes) ───────────────────

create table if not exists seguros_kyc_verificaciones (
  id               uuid primary key default gen_random_uuid(),
  lead_id          uuid references seguros_leads(id) on delete set null,
  rut              text not null,
  proveedor        text not null,
  proveedor_tx_id  text,
  decision         text not null,            -- aprobado | rechazado | inconcluso | revision_manual
  documento_valido boolean not null default false,
  liveness_score   numeric(4,3) not null default 0,
  face_match_score numeric(4,3) not null default 0,
  verificado_at    text not null,            -- timestamp incluido en el payload firmado
  payload_hash     text not null,            -- sha256 del JSON canónico
  prev_hash        text not null,            -- hash del registro anterior (cadena)
  certificado_id   text not null unique,     -- sha256(prev_hash + payload_hash) = folio forense
  created_at       timestamptz not null default now()
);

create index if not exists kyc_verif_rut_idx on seguros_kyc_verificaciones (rut);
create index if not exists kyc_verif_cert_idx on seguros_kyc_verificaciones (certificado_id);

-- Inmutabilidad: prohibido modificar o borrar un certificado emitido.
create or replace function seguros_kyc_no_mutar() returns trigger as $$
begin
  raise exception 'seguros_kyc_verificaciones es append-only (registro forense inmutable)';
end;
$$ language plpgsql;

drop trigger if exists kyc_verif_inmutable on seguros_kyc_verificaciones;
create trigger kyc_verif_inmutable
  before update or delete on seguros_kyc_verificaciones
  for each row execute function seguros_kyc_no_mutar();

-- ─────────────────── Cola de revisión manual (fallback humano) ───────────────────

create table if not exists seguros_kyc_revision_manual (
  id          uuid primary key default gen_random_uuid(),
  lead_id     uuid references seguros_leads(id) on delete set null,
  rut         text not null,
  motivo      text,
  estado      text not null default 'pendiente',   -- pendiente | resuelto | rechazado
  asignado_a  text,                                 -- agente humano (cuñado)
  resuelto_at timestamptz,
  created_at  timestamptz not null default now()
);

create index if not exists kyc_revision_estado_idx on seguros_kyc_revision_manual (estado);

-- ─────────────────── RLS cerrado por defecto ───────────────────
alter table seguros_kyc_verificaciones  enable row level security;
alter table seguros_kyc_revision_manual enable row level security;
