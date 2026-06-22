"use client";

/**
 * Martínez Frenkel Seguros Tech — Landing + Cotizador (MVP Fase 1).
 *
 * UX "asesor invisible" (Diseñador UX/UI): la asesoría obligatoria y el
 * consentimiento (Ley 21.719) se integran en un wizard de 3 pasos en vez de un
 * muro legal. El RUT y el contacto NO se guardan desde el browser: viajan al
 * backend (POST /seguros/cotizar), que valida, asesora y persiste (DEC-005).
 */

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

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
          ? `Leí tu permiso: ${leido}. Confirma estos datos: ${data.faltantes.join(", ")}.`
          : `Listo, leí tu permiso: ${leido}. Revisa y continúa.`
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
        <div style={S.brandWrap}>
          <Logo />
          <div>
            <div style={S.brandName}>Martínez Frenkel</div>
            <div style={S.brandSub}>Corredora de Seguros</div>
          </div>
        </div>
        <span style={S.badge}>🇨🇱 Chile · Digital</span>
      </header>

      <section style={S.hero}>
        <span style={S.eyebrow}>SEGURO AUTOMOTRIZ</span>
        <h1 style={S.h1}>El seguro de tu auto,<br />sin vueltas ni letra chica.</h1>
        <p style={S.sub}>
          No te llenamos de opciones. Te hacemos 2 preguntas y un asesor experto te
          deja <strong>3 alternativas claras</strong>, con una recomendación honesta.
        </p>
        <div style={S.trustRow}>
          <span style={S.chip}>🔒 Datos protegidos · Ley 21.719</span>
          <span style={S.chip}>👤 Asesoría humana real</span>
          <span style={S.chip}>✓ Cotizar no tiene costo</span>
        </div>
      </section>

      <section style={S.card}>
        <Stepper paso={paso} />

        {paso === 1 && (
          <div style={S.form}>
            <h2 style={S.h2}>Tu vehículo</h2>

            <label className="mf-upload" style={S.upload}>
              <input type="file" accept="image/*,application/pdf" style={{ display: "none" }}
                onChange={(e) => subirPermiso(e.target.files?.[0])} />
              <span style={S.uploadIcon}>📷</span>
              <span>
                <strong style={{ color: "var(--ink)" }}>
                  {leyendo ? "Leyendo tu permiso…" : "Sube tu permiso de circulación"}
                </strong>
                <br /><small style={S.muted}>y completamos los datos por ti — o escríbelos abajo</small>
              </span>
            </label>
            {ocrMsg && <div style={S.ocrOk}>✓ {ocrMsg}</div>}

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
            <button className="mf-btn" style={S.primary}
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
              <button className="mf-btn mf-ghost" style={S.ghost} onClick={() => setPaso(1)}>← Volver</button>
              <button className="mf-btn" style={S.primary} disabled={enviando} onClick={cotizar}>
                {enviando ? "Cotizando…" : "Ver mis 3 opciones"}
              </button>
            </div>
          </div>
        )}

        {paso === 3 && resultado && resultado.requiere_revision && (
          <div style={S.form}>
            <div style={S.rojo}>
              <strong>Necesitamos revisar tu caso personalmente</strong>
              <p style={{ margin: "8px 0" }}>{resultado.mensaje_legal}</p>
              <small style={{ color: "#7f1d1d" }}>
                {resultado.veredicto.razones.join(" · ")}
              </small>
            </div>
            <p style={S.muted}>
              Uno de nuestros asesores ya fue notificado y te contactará. No te
              preocupes, estás en buenas manos.
            </p>
            <button className="mf-btn" style={S.primary} onClick={() => { setPaso(1); setResultado(null); }}>
              Volver al inicio
            </button>
          </div>
        )}

        {paso === 3 && resultado && !resultado.requiere_revision && (
          <div style={S.form}>
            {resultado.veredicto.semaforo === "amarillo" && (
              <div style={S.amarillo}>
                Tu vehículo es asegurable con condiciones: {resultado.veredicto.razones.join(" · ")}
              </div>
            )}

            <div style={S.asesor}>
              <strong>Tu asesor seleccionó 3 opciones para ti</strong>
              <p style={{ margin: "6px 0 0", color: "var(--ink-soft)" }}>{resultado.asesoria.recomendacion}</p>
            </div>

            <div style={S.quotes}>
              {resultado.opciones.map((o) => (
                <div key={o.nivel} className="mf-opt"
                  style={{ ...S.quote, ...(o.recomendada ? S.quoteTop : {}) }}>
                  {o.recomendada && <span style={S.tag}>★ Te recomiendo esta</span>}
                  <div style={S.qHead}>
                    <strong style={S.nivel}>{o.nivel}</strong>
                    <span style={o.recomendada ? S.focoGold : S.foco}>{o.foco}</span>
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
                <small key={a} style={{ display: "block", color: "var(--ink-soft)", marginTop: 4 }}>• {a}</small>
              ))}
            </div>

            <button className="mf-btn" style={S.primary} onClick={() => { setPaso(1); setResultado(null); }}>
              Cotizar otro vehículo
            </button>
          </div>
        )}
      </section>

      <footer style={S.footer}>
        <div style={S.footBrand}>Martínez Frenkel · Corredora de Seguros</div>
        <div>Comparamos HDI · Consorcio · BICE y más aseguradoras de Chile</div>
        <div style={S.footFine}>
          En proceso de inscripción ante la CMF · Datos protegidos bajo la Ley 21.719
        </div>
      </footer>
    </main>
  );
}

function Logo() {
  return (
    <svg width="40" height="40" viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <path d="M20 2.5 L35 8 V20.5 C35 30 28.5 35.8 20 38 C11.5 35.8 5 30 5 20.5 V8 Z"
        fill="url(#mfg)" />
      <path d="M20 2.5 L35 8 V20.5 C35 30 28.5 35.8 20 38 C11.5 35.8 5 30 5 20.5 V8 Z"
        fill="none" stroke="#b5892b" strokeWidth="0.8" strokeOpacity="0.6" />
      <text x="20" y="25.5" textAnchor="middle" fontSize="13.5" fontWeight="800"
        fill="#ffffff" fontFamily="system-ui, sans-serif" letterSpacing="-0.5">MF</text>
      <defs>
        <linearGradient id="mfg" x1="4" y1="2" x2="36" y2="38" gradientUnits="userSpaceOnUse">
          <stop stopColor="#1e3a5f" />
          <stop offset="1" stopColor="#0b2440" />
        </linearGradient>
      </defs>
    </svg>
  );
}

function Stepper({ paso }: { paso: number }) {
  const labels = ["Vehículo", "Tus datos", "Tus 3 opciones"];
  return (
    <div style={S.stepper}>
      {labels.map((l, i) => (
        <div key={l} style={S.step}>
          <div style={{ ...S.dot, ...(paso >= i + 1 ? S.dotOn : {}) }}>
            {paso > i + 1 ? "✓" : i + 1}
          </div>
          <span style={{ color: paso >= i + 1 ? "var(--ink)" : "#9aa7b6", fontWeight: paso === i + 1 ? 700 : 500 }}>{l}</span>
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
      <input className="mf-input" style={S.input} value={value} type={type} placeholder={placeholder}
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
      <select className="mf-input" style={S.input} value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </label>
  );
}

const S: Record<string, React.CSSProperties> = {
  page: { minHeight: "100vh", maxWidth: 840, margin: "0 auto", padding: "0 20px 64px" },

  header: { display: "flex", justifyContent: "space-between", alignItems: "center",
    padding: "26px 0 14px" },
  brandWrap: { display: "flex", alignItems: "center", gap: 12 },
  brandName: { fontWeight: 800, letterSpacing: -0.4, fontSize: 18, color: "#0b2440", lineHeight: 1.1 },
  brandSub: { fontSize: 11.5, color: "#8a97a6", letterSpacing: 1.4, textTransform: "uppercase" },
  badge: { fontSize: 12.5, color: "#1e3a5f", background: "#fff", border: "1px solid #e7ebf0",
    padding: "6px 12px", borderRadius: 999, fontWeight: 600 },

  hero: { padding: "26px 0 30px" },
  eyebrow: { fontSize: 12, fontWeight: 700, letterSpacing: 2, color: "#b5892b",
    textTransform: "uppercase" },
  h1: { fontSize: 42, lineHeight: 1.07, margin: "12px 0 14px", letterSpacing: -1.6,
    fontWeight: 800, color: "#0b2440" },
  sub: { fontSize: 18, color: "#5b6b7f", margin: 0, maxWidth: 580, lineHeight: 1.55 },
  trustRow: { display: "flex", gap: 8, flexWrap: "wrap", marginTop: 22 },
  chip: { fontSize: 12.5, color: "#3c4a5a", background: "#fff", border: "1px solid #e7ebf0",
    padding: "7px 12px", borderRadius: 999, fontWeight: 500,
    boxShadow: "0 1px 2px rgba(11,36,64,0.04)" },

  card: { background: "#fff", borderRadius: 22, padding: "30px", marginTop: 6,
    boxShadow: "0 24px 60px rgba(11,36,64,0.09), 0 2px 6px rgba(11,36,64,0.04)",
    border: "1px solid #edf1f6" },

  stepper: { display: "flex", gap: 6, marginBottom: 26 },
  step: { display: "flex", alignItems: "center", gap: 9, flex: 1, fontSize: 13 },
  dot: { width: 28, height: 28, borderRadius: 999, background: "#eef2f7",
    display: "grid", placeItems: "center", fontWeight: 700, color: "#9aa7b6", fontSize: 13,
    flexShrink: 0 },
  dotOn: { background: "linear-gradient(135deg, #1e3a5f, #0b2440)", color: "#fff",
    boxShadow: "0 4px 10px rgba(11,36,64,0.25)" },

  form: { display: "flex", flexDirection: "column", gap: 16 },
  h2: { fontSize: 21, margin: 0, color: "#0b2440", letterSpacing: -0.3 },
  row: { display: "flex", gap: 12, flexWrap: "wrap" },
  field: { display: "flex", flexDirection: "column", gap: 6, flex: 1, minWidth: 140 },
  label: { fontSize: 12.5, color: "#6b7889", fontWeight: 600 },
  input: { padding: "12px 14px", borderRadius: 11, border: "1px solid #dde4ec",
    fontSize: 15, outline: "none", background: "#fff", color: "#0b2440" },

  upload: { display: "flex", alignItems: "center", gap: 14, cursor: "pointer",
    border: "1.5px dashed #c3d0de", borderRadius: 14, padding: "16px 18px", background: "#f7fafd" },
  uploadIcon: { fontSize: 22, width: 42, height: 42, borderRadius: 10, background: "#eaf1f9",
    display: "grid", placeItems: "center", flexShrink: 0 },
  ocrOk: { background: "#f0fdf4", border: "1px solid #bbf7d0", borderRadius: 12,
    padding: "12px 14px", fontSize: 13.5, color: "#166534", fontWeight: 500 },

  consent: { display: "flex", gap: 10, alignItems: "flex-start", fontSize: 13,
    color: "#5b6b7f", background: "#f7fafd", padding: 14, borderRadius: 12,
    border: "1px solid #eef2f7" },
  primary: { background: "linear-gradient(135deg, #1e3a5f, #0b2440)", color: "#fff",
    border: "none", borderRadius: 12, padding: "15px 22px", fontSize: 15, fontWeight: 700,
    cursor: "pointer", flex: 1, boxShadow: "0 8px 20px rgba(11,36,64,0.18)" },
  ghost: { background: "#fff", color: "#3c4a5a", border: "1px solid #dde4ec",
    borderRadius: 12, padding: "15px 22px", fontSize: 15, fontWeight: 600, cursor: "pointer" },
  error: { color: "#dc2626", fontSize: 14, margin: 0, fontWeight: 500 },

  asesor: { background: "linear-gradient(135deg, #f3f8fd, #eef4fb)",
    border: "1px solid #d8e6f5", borderRadius: 16, padding: 18, fontSize: 15.5, color: "#0b2440" },
  rojo: { background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 16,
    padding: 18, fontSize: 15, color: "#991b1b" },
  amarillo: { background: "#fffbeb", border: "1px solid #fde68a", borderRadius: 12,
    padding: 13, fontSize: 13.5, color: "#92400e", fontWeight: 500 },

  quotes: { display: "flex", flexDirection: "column", gap: 14 },
  quote: { border: "1px solid #e7ebf0", borderRadius: 16, padding: "20px", position: "relative",
    background: "#fff" },
  quoteTop: { border: "2px solid #b5892b", background: "linear-gradient(180deg,#fffdf7,#fff)",
    boxShadow: "0 12px 30px rgba(181,137,43,0.14)" },
  tag: { position: "absolute", top: -11, left: 18,
    background: "linear-gradient(135deg,#c79a36,#b5892b)", color: "#fff",
    fontSize: 11.5, fontWeight: 700, padding: "4px 12px", borderRadius: 999,
    boxShadow: "0 4px 10px rgba(181,137,43,0.3)" },
  qHead: { display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 8 },
  nivel: { fontSize: 16, color: "#0b2440", fontWeight: 800 },
  foco: { fontSize: 11.5, fontWeight: 700, color: "#1e3a5f", background: "#eaf1f9",
    padding: "3px 11px", borderRadius: 999 },
  focoGold: { fontSize: 11.5, fontWeight: 700, color: "#8a6a1f", background: "#f4ecd8",
    padding: "3px 11px", borderRadius: 999 },
  muted: { color: "#6b7889", fontSize: 14 },
  price: { fontSize: 30, fontWeight: 800, margin: "10px 0 2px", letterSpacing: -1.2, color: "#0b2440" },
  mo: { fontSize: 14, fontWeight: 500, color: "#8a97a6" },
  porque: { fontSize: 13.5, color: "#44515f", margin: "10px 0 0", lineHeight: 1.55 },
  diagTitle: { fontSize: 12.5, color: "#6b7889", fontWeight: 600, margin: "6px 0 0",
    letterSpacing: 0.2 },
  cov: { margin: "12px 0 0", padding: 0, listStyle: "none", display: "flex",
    flexWrap: "wrap", gap: "5px 16px", fontSize: 12.5, color: "#44515f" },
  legal: { background: "#f7fafd", borderRadius: 12, padding: 14, fontSize: 13, color: "#44515f",
    border: "1px solid #eef2f7" },

  footer: { textAlign: "center", color: "#8a97a6", fontSize: 12.5, padding: "34px 0 0",
    lineHeight: 1.8 },
  footBrand: { color: "#5b6b7f", fontWeight: 700, fontSize: 13 },
  footFine: { fontSize: 11.5, color: "#9aa7b6" },
};
