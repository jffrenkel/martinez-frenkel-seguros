"use client";

/**
 * Martínez Frenkel Seguros Tech — Landing + Cotizador (MVP Fase 1).
 *
 * UX "asesor invisible" (DEC, Diseñador UX/UI): la asesoría obligatoria y el
 * consentimiento (Ley 21.719) se integran en un wizard de 3 pasos en vez de un
 * muro legal. El RUT y el contacto NO se guardan desde el browser: viajan al
 * backend (POST /seguros/cotizar), que valida, asesora y persiste (DEC-005).
 */

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Opcion = {
  nivel: "Esencial" | "Recomendada" | "Blindaje Total";
  foco: string;
  aseguradora: string;
  plan: string;
  prima_mensual_clp: number;
  prima_anual_clp: number;
  deducible_uf: number;
  beneficios: string[];
  por_que_para_ti: string;
  recomendada: boolean;
};

type Veredicto = {
  semaforo: "verde" | "amarillo" | "rojo";
  asegurable: boolean;
  razones: string[];
};

type Resultado = {
  lead_id: string;
  puede_emitir: boolean;
  veredicto: Veredicto;
  opciones: Opcion[];
  requiere_revision: boolean;
  asesoria: { recomendacion: string; motivo: string; advertencias: string[] };
  mensaje_legal: string;
};

const CLP = (n: number) => "$" + n.toLocaleString("es-CL") + " CLP";

export default function SegurosPage() {
  const [paso, setPaso] = useState(1);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resultado, setResultado] = useState<Resultado | null>(null);

  // Paso 1: vehículo + diagnóstico. Paso 2: contacto + consentimiento.
  const [veh, setVeh] = useState({ marca: "", modelo: "", anio: "2020", uso: "particular" });
  const [diag, setDiag] = useState({ prioridad: "equilibrio", uso_frecuencia: "diario" });
  const [contacto, setContacto] = useState({
    nombre: "", rut: "", email: "", telefono: "", comuna: "",
  });
  const [consent, setConsent] = useState(false);

  // Zero-Touch OCR: feedback de la lectura del documento.
  const [ocrMsg, setOcrMsg] = useState<string | null>(null);
  const [leyendo, setLeyendo] = useState(false);

  async function subirPermiso(file: File | undefined) {
    if (!file) return;
    setOcrMsg(null);
    setLeyendo(true);
    try {
      // Demo: enviamos solo la referencia del archivo (el binario iría a Storage).
      const res = await fetch(`${API}/seguros/ocr/extraer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tipo: "permiso_circulacion", documento_ref: `upload://${file.name}` }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error("No pudimos leer el documento.");
      const c = data.campos || {};
      setVeh((v) => ({
        ...v,
        marca: c.marca ?? v.marca,
        modelo: c.modelo ?? v.modelo,
        anio: c.anio != null ? String(c.anio) : v.anio,
      }));
      const leido = [c.marca, c.modelo, c.anio].filter(Boolean).join(" ");
      setOcrMsg(
        data.faltantes?.length
          ? `✓ Leí tu permiso: ${leido}. Confirma estos datos: ${data.faltantes.join(", ")}.`
          : `✓ Listo, leí tu permiso: ${leido}. Revisa y continúa.`
      );
    } catch (e: any) {
      setOcrMsg("No pudimos leer el documento. Ingresa los datos a mano.");
    } finally {
      setLeyendo(false);
    }
  }

  async function cotizar() {
    setError(null);
    if (!consent) { setError("Necesitas aceptar el tratamiento de datos para cotizar."); return; }
    setEnviando(true);
    try {
      const res = await fetch(`${API}/seguros/cotizar`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ramo: "automotriz",
          contacto,
          vehiculo: { ...veh, anio: Number(veh.anio) },
          diagnostico: diag,
          consent_datos: consent,
          consent_contacto: true,
          origen: "web",
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "No pudimos cotizar. Revisa los datos.");
      setResultado(data);
      setPaso(3);
    } catch (e: any) {
      setError(e.message || "Error de conexión con el cotizador.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main style={S.page}>
      <header style={S.header}>
        <div style={S.brand}>MF · Seguros Tech</div>
        <span style={S.badge}>Corredora digital · Chile</span>
      </header>

      <section style={S.hero}>
        <h1 style={S.h1}>El seguro de tu auto, claro y en 1 minuto.</h1>
        <p style={S.sub}>
          Comparamos las mejores aseguradoras de Chile por ti. Sin letra chica,
          con un asesor humano cuando lo necesites.
        </p>
      </section>

      <section style={S.card}>
        <Stepper paso={paso} />

        {paso === 1 && (
          <div style={S.form}>
            <h2 style={S.h2}>Tu vehículo</h2>

            <label style={S.upload}>
              <input type="file" accept="image/*,application/pdf" style={{ display: "none" }}
                onChange={(e) => subirPermiso(e.target.files?.[0])} />
              <span style={{ fontSize: 22 }}>📷</span>
              <span>
                <strong>{leyendo ? "Leyendo tu permiso…" : "Sube tu permiso de circulación"}</strong>
                <br /><small style={S.muted}>y lo lleno por ti — o escríbelo más abajo</small>
              </span>
            </label>
            {ocrMsg && <div style={S.ocrOk}>{ocrMsg}</div>}

            <div style={S.row}>
              <Input label="Marca" value={veh.marca}
                onChange={(v) => setVeh({ ...veh, marca: v })} placeholder="Toyota" />
              <Input label="Modelo" value={veh.modelo}
                onChange={(v) => setVeh({ ...veh, modelo: v })} placeholder="Corolla" />
            </div>
            <div style={S.row}>
              <Input label="Año" value={veh.anio} type="number"
                onChange={(v) => setVeh({ ...veh, anio: v })} />
              <Select label="Uso" value={veh.uso}
                onChange={(v) => setVeh({ ...veh, uso: v })}
                options={[["particular", "Particular"], ["comercial", "Comercial"]]} />
            </div>

            <p style={S.diagTitle}>Para asesorarte bien, cuéntanos:</p>
            <div style={S.row}>
              <Select label="¿Cada cuánto lo usas?" value={diag.uso_frecuencia}
                onChange={(v) => setDiag({ ...diag, uso_frecuencia: v })}
                options={[["diario", "A diario"], ["fin_de_semana", "Fin de semana"]]} />
              <Select label="¿Tu prioridad?" value={diag.prioridad}
                onChange={(v) => setDiag({ ...diag, prioridad: v })}
                options={[["ahorro", "Pagar lo menos posible"],
                          ["equilibrio", "Buen equilibrio"],
                          ["proteccion", "Máxima protección"]]} />
            </div>
            <button style={S.primary}
              disabled={!veh.marca || !veh.modelo}
              onClick={() => setPaso(2)}>Continuar →</button>
          </div>
        )}

        {paso === 2 && (
          <div style={S.form}>
            <h2 style={S.h2}>¿A quién cotizamos?</h2>
            <div style={S.row}>
              <Input label="Nombre" value={contacto.nombre}
                onChange={(v) => setContacto({ ...contacto, nombre: v })} placeholder="Tu nombre" />
              <Input label="RUT" value={contacto.rut}
                onChange={(v) => setContacto({ ...contacto, rut: v })} placeholder="12.345.678-9" />
            </div>
            <div style={S.row}>
              <Input label="Email" value={contacto.email} type="email"
                onChange={(v) => setContacto({ ...contacto, email: v })} placeholder="tu@email.cl" />
              <Input label="Teléfono" value={contacto.telefono}
                onChange={(v) => setContacto({ ...contacto, telefono: v })} placeholder="+56 9 ..." />
            </div>
            <Input label="Comuna" value={contacto.comuna}
              onChange={(v) => setContacto({ ...contacto, comuna: v })} placeholder="Las Condes" />

            <label style={S.consent}>
              <input type="checkbox" checked={consent}
                onChange={(e) => setConsent(e.target.checked)} />
              <span>
                Autorizo el tratamiento de mis datos para esta cotización, conforme
                a la Ley 21.719. No se realiza ningún cobro.
              </span>
            </label>

            {error && <p style={S.error}>{error}</p>}
            <div style={S.row}>
              <button style={S.ghost} onClick={() => setPaso(1)}>← Volver</button>
              <button style={S.primary} disabled={enviando} onClick={cotizar}>
                {enviando ? "Cotizando…" : "Ver mis precios"}
              </button>
            </div>
          </div>
        )}

        {paso === 3 && resultado && resultado.requiere_revision && (
          <div style={S.form}>
            <div style={S.rojo}>
              <strong>🔴 Necesitamos revisar tu caso</strong>
              <p style={{ margin: "8px 0" }}>{resultado.mensaje_legal}</p>
              <small style={{ color: "#7f1d1d" }}>
                {resultado.veredicto.razones.join(" · ")}
              </small>
            </div>
            <p style={S.muted}>
              Uno de nuestros asesores (Joseph o tu corredor) ya fue notificado y te
              contactará. No te preocupes, estás en buenas manos.
            </p>
            <button style={S.primary} onClick={() => { setPaso(1); setResultado(null); }}>
              Volver al inicio
            </button>
          </div>
        )}

        {paso === 3 && resultado && !resultado.requiere_revision && (
          <div style={S.form}>
            {resultado.veredicto.semaforo === "amarillo" && (
              <div style={S.amarillo}>
                🟡 Tu vehículo es asegurable con condiciones: {resultado.veredicto.razones.join(" · ")}
              </div>
            )}

            <div style={S.asesor}>
              <strong>🧭 Tu asesor seleccionó 3 opciones para ti</strong>
              <p style={{ margin: "6px 0 0" }}>{resultado.asesoria.recomendacion}</p>
            </div>

            <div style={S.quotes}>
              {resultado.opciones.map((o) => (
                <div key={o.nivel} style={{ ...S.quote, ...(o.recomendada ? S.quoteTop : {}) }}>
                  {o.recomendada && <span style={S.tag}>★ Te recomiendo esta</span>}
                  <div style={S.qHead}>
                    <strong>{o.nivel}</strong>
                    <span style={S.foco}>{o.foco}</span>
                  </div>
                  <div style={S.price}>{CLP(o.prima_mensual_clp)}<span style={S.mo}>/mes</span></div>
                  <div style={S.muted}>{o.aseguradora} · {o.plan} · deducible {o.deducible_uf} UF</div>
                  <p style={S.porque}>{o.por_que_para_ti}</p>
                  <ul style={S.cov}>{o.beneficios.map((b) => <li key={b}>✓ {b}</li>)}</ul>
                </div>
              ))}
            </div>

            <div style={S.legal}>
              <p style={{ margin: 0 }}>⚖️ {resultado.mensaje_legal}</p>
              {resultado.asesoria.advertencias.map((a) => (
                <small key={a} style={{ display: "block", color: "#64748b" }}>• {a}</small>
              ))}
            </div>

            <button style={S.primary} onClick={() => { setPaso(1); setResultado(null); }}>
              Cotizar otro vehículo
            </button>
          </div>
        )}
      </section>

      <footer style={S.footer}>
        Martínez Frenkel Seguros Tech · En proceso de inscripción CMF · Datos
        protegidos bajo Ley 21.719
      </footer>
    </main>
  );
}

function Stepper({ paso }: { paso: number }) {
  const labels = ["Vehículo", "Tus datos", "Tus precios"];
  return (
    <div style={S.stepper}>
      {labels.map((l, i) => (
        <div key={l} style={S.step}>
          <div style={{ ...S.dot, ...(paso >= i + 1 ? S.dotOn : {}) }}>{i + 1}</div>
          <span style={{ color: paso >= i + 1 ? "#0f172a" : "#94a3b8" }}>{l}</span>
        </div>
      ))}
    </div>
  );
}

function Input({ label, value, onChange, placeholder, type = "text" }: {
  label: string; value: string; onChange: (v: string) => void;
  placeholder?: string; type?: string;
}) {
  return (
    <label style={S.field}>
      <span style={S.label}>{label}</span>
      <input style={S.input} value={value} type={type} placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)} />
    </label>
  );
}

function Select({ label, value, onChange, options }: {
  label: string; value: string; onChange: (v: string) => void; options: [string, string][];
}) {
  return (
    <label style={S.field}>
      <span style={S.label}>{label}</span>
      <select style={S.input} value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </label>
  );
}

const S: Record<string, React.CSSProperties> = {
  page: { minHeight: "100vh", background: "#f8fafc", color: "#0f172a",
    fontFamily: "system-ui, -apple-system, Segoe UI, sans-serif",
    maxWidth: 760, margin: "0 auto", padding: "0 20px 60px" },
  header: { display: "flex", justifyContent: "space-between", alignItems: "center",
    padding: "22px 0" },
  brand: { fontWeight: 800, letterSpacing: -0.5, fontSize: 18 },
  badge: { fontSize: 12, color: "#0369a1", background: "#e0f2fe",
    padding: "4px 10px", borderRadius: 999 },
  hero: { padding: "20px 0 28px" },
  h1: { fontSize: 34, lineHeight: 1.1, margin: "0 0 12px", letterSpacing: -1 },
  sub: { fontSize: 17, color: "#475569", margin: 0, maxWidth: 540 },
  card: { background: "#fff", borderRadius: 20, padding: 28,
    boxShadow: "0 10px 40px rgba(2,6,23,0.06)", border: "1px solid #eef2f7" },
  stepper: { display: "flex", gap: 8, marginBottom: 24 },
  step: { display: "flex", alignItems: "center", gap: 8, flex: 1, fontSize: 13 },
  dot: { width: 26, height: 26, borderRadius: 999, background: "#e2e8f0",
    display: "grid", placeItems: "center", fontWeight: 700, color: "#94a3b8", fontSize: 13 },
  dotOn: { background: "#0f172a", color: "#fff" },
  form: { display: "flex", flexDirection: "column", gap: 16 },
  h2: { fontSize: 20, margin: 0 },
  row: { display: "flex", gap: 12, flexWrap: "wrap" },
  field: { display: "flex", flexDirection: "column", gap: 6, flex: 1, minWidth: 140 },
  label: { fontSize: 13, color: "#64748b", fontWeight: 600 },
  input: { padding: "12px 14px", borderRadius: 12, border: "1px solid #e2e8f0",
    fontSize: 15, outline: "none", background: "#fff" },
  consent: { display: "flex", gap: 10, alignItems: "flex-start", fontSize: 13,
    color: "#475569", background: "#f8fafc", padding: 14, borderRadius: 12 },
  primary: { background: "#0f172a", color: "#fff", border: "none", borderRadius: 12,
    padding: "14px 20px", fontSize: 15, fontWeight: 700, cursor: "pointer", flex: 1 },
  ghost: { background: "transparent", color: "#475569", border: "1px solid #e2e8f0",
    borderRadius: 12, padding: "14px 20px", fontSize: 15, cursor: "pointer" },
  error: { color: "#dc2626", fontSize: 14, margin: 0 },
  asesor: { background: "#f0f9ff", border: "1px solid #bae6fd", borderRadius: 14,
    padding: 16, fontSize: 15 },
  rojo: { background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 14,
    padding: 16, fontSize: 15, color: "#991b1b" },
  amarillo: { background: "#fffbeb", border: "1px solid #fde68a", borderRadius: 12,
    padding: 12, fontSize: 13, color: "#92400e" },
  foco: { fontSize: 12, fontWeight: 700, color: "#0369a1", background: "#e0f2fe",
    padding: "2px 10px", borderRadius: 999 },
  porque: { fontSize: 13.5, color: "#334155", margin: "8px 0 0", lineHeight: 1.5 },
  diagTitle: { fontSize: 13, color: "#64748b", fontWeight: 600, margin: "4px 0 0" },
  upload: { display: "flex", alignItems: "center", gap: 12, cursor: "pointer",
    border: "2px dashed #cbd5e1", borderRadius: 14, padding: 16, background: "#f8fafc" },
  ocrOk: { background: "#f0fdf4", border: "1px solid #bbf7d0", borderRadius: 12,
    padding: 12, fontSize: 13.5, color: "#166534" },
  quotes: { display: "flex", flexDirection: "column", gap: 12 },
  quote: { border: "1px solid #e2e8f0", borderRadius: 14, padding: 18, position: "relative" },
  quoteTop: { borderColor: "#0f172a", borderWidth: 2, boxShadow: "0 6px 20px rgba(2,6,23,0.08)" },
  tag: { position: "absolute", top: -10, left: 16, background: "#0f172a", color: "#fff",
    fontSize: 11, fontWeight: 700, padding: "3px 10px", borderRadius: 999 },
  qHead: { display: "flex", justifyContent: "space-between", alignItems: "baseline" },
  muted: { color: "#64748b", fontSize: 14 },
  price: { fontSize: 28, fontWeight: 800, margin: "8px 0 2px", letterSpacing: -1 },
  mo: { fontSize: 14, fontWeight: 500, color: "#64748b" },
  cov: { margin: "10px 0 0", padding: 0, listStyle: "none", display: "flex",
    flexWrap: "wrap", gap: "4px 14px", fontSize: 13, color: "#334155" },
  legal: { background: "#f8fafc", borderRadius: 12, padding: 14, fontSize: 13, color: "#334155" },
  footer: { textAlign: "center", color: "#94a3b8", fontSize: 12, padding: "30px 0 0" },
};
