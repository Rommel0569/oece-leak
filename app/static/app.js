/* oece-leak: lógica de la interfaz. JavaScript puro, sin dependencias. Solo consume /salud, /calidad y /predecir. */
"use strict";

const EXTENSIONES = [".xlsx", ".xls", ".csv"];
const POR_PAGINA = 25;
const UMBRAL_TEXTO = "1 %";
const $ = (id) => document.getElementById(id);

const estado = {
  modelo: false, corte: null, archivo: null, filas: [], vista: [], pagina: 1,
  orden: { col: "posicion", dir: "asc" }, ultimoTop: null,
};

/* ---------------- utilidades ---------------- */
const fmtEntero = (n) => Number(n).toLocaleString("es-PE");
const fmtPct = (x, dec = 2) => `${(100 * x).toLocaleString("es-PE", { minimumFractionDigits: dec, maximumFractionDigits: dec })} %`;
function fmtTamano(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toLocaleString("es-PE", { maximumFractionDigits: 1 })} KB`;
  return `${(bytes / 1024 / 1024).toLocaleString("es-PE", { maximumFractionDigits: 1 })} MB`;
}
function fmtFecha(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || "");
  return m ? `${m[3]}/${m[2]}/${m[1]}` : (iso || "");
}
function el(tag, attrs = {}, ...hijos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") e.className = v; else if (k === "text") e.textContent = v; else e.setAttribute(k, v);
  }
  for (const h of hijos) e.append(h);
  return e;
}

/* ---------------- mensajes de error (nunca trazas técnicas) ---------------- */
function traducirError(status, detalle) {
  const d = typeof detalle === "string" ? detalle : "";
  if (status === 415) return ["Formato de archivo no admitido.", "Seleccione el archivo de CONVOCATORIAS del OECE en formato .xlsx, .xls o .csv."];
  if (status === 503) return ["El modelo no está disponible en el servidor.", "Pida al administrador que monte la carpeta del modelo (results/producto/modelo) y reinicie el servicio."];
  if (status === 422) {
    if (d.includes("descripcion_item")) return ["Falta la columna descripcion_item.", "Use el archivo completo de CONVOCATORIAS del OECE, que incluye la descripción de cada ítem."];
    if (d.includes("calidad de fechas")) return ["El archivo no pasó el control de calidad de fechas.",
      "Más del 1 % de las convocatorias cae en fin de semana o tiene plazos negativos; suele ocurrir cuando las fechas se guardaron con el día y el mes intercambiados. Vuelva a descargar el archivo original del OECE y súbalo sin abrirlo ni guardarlo de nuevo en Excel."];
    const col = /Falta la columna '?([\w]+)'?/.exec(d);
    if (col) return [`Falta la columna ${col[1]}.`, "Compruebe que sea un archivo de CONVOCATORIAS del OECE con sus columnas originales."];
    if (d.includes("No se pudo leer")) return ["No se pudo leer el archivo.", "Verifique que no esté dañado ni protegido con contraseña y que sea el archivo de CONVOCATORIAS del OECE."];
    return ["El archivo no se pudo procesar.", "Compruebe que sea el archivo de CONVOCATORIAS del OECE, sin modificaciones."];
  }
  if (status === 0) return ["No se pudo conectar con el servicio.", "Compruebe que el servicio esté en ejecución y vuelva a intentarlo."];
  return ["Ocurrió un problema inesperado en el servidor.", "Vuelva a intentarlo; si persiste, avise al administrador del servicio."];
}
function mostrarError([titulo, accion]) {
  const caja = $("mensajes");
  caja.replaceChildren(el("div", { class: "error" },
    el("h3", { text: `No se pudo completar: ${titulo}` }),
    el("p", { text: `Qué hacer: ${accion}` })));
}
const limpiarError = () => $("mensajes").replaceChildren();

async function pedir(url, opciones) {
  let r;
  try { r = await fetch(url, opciones); } catch { throw { status: 0 }; }
  let cuerpo = null;
  try { cuerpo = await r.json(); } catch { /* respuesta no JSON */ }
  if (!r.ok) throw { status: r.status, detalle: cuerpo && cuerpo.detail };
  return cuerpo;
}

/* ---------------- pasos ---------------- */
function marcarPaso(actual, hechos) {
  for (const n of [1, 2, 3]) {
    const li = $(`indicador-${n}`), txt = $(`estado-paso-${n}`);
    li.classList.toggle("hecho", hechos.includes(n));
    if (n === actual) { li.setAttribute("aria-current", "step"); txt.textContent = "actual"; }
    else { li.removeAttribute("aria-current"); txt.textContent = hechos.includes(n) ? "completado" : "pendiente"; }
  }
}
function actualizarBotones(ocupado = false) {
  $("btn-calidad").disabled = ocupado || !estado.archivo;
  $("btn-ranking").disabled = ocupado || !estado.archivo || !estado.modelo;
}

/* ---------------- estado del modelo (GET /salud) ---------------- */
async function consultarSalud() {
  const caja = $("estado"), txt = $("estado-texto");
  try {
    const s = await pedir("/salud");
    estado.modelo = !!s.modelo_cargado; estado.corte = s.fecha_corte;
    if (estado.modelo) {
      caja.className = "estado estado--ok";
      txt.textContent = `Modelo cargado: sí · corte ${fmtFecha(s.fecha_corte)} · ${fmtEntero(s.n_entrenamiento)} procesos de entrenamiento`;
    } else {
      caja.className = "estado estado--error";
      const motivo = /FileNotFound|No such file/.test(s.error_modelo || "")
        ? "no se encontró el archivo del modelo en el servidor (falta montar la carpeta del modelo)"
        : "el archivo del modelo no se pudo cargar";
      txt.textContent = `Modelo cargado: no. Motivo: ${motivo}. No se puede generar el ranking.`;
    }
  } catch {
    estado.modelo = false;
    caja.className = "estado estado--error";
    txt.textContent = "Servicio no disponible: no se pudo consultar el estado del modelo.";
  }
  actualizarBotones();
}

/* ---------------- paso 1: archivo ---------------- */
function elegirArchivo(f) {
  limpiarError();
  if (!f) return;
  const nombre = f.name.toLowerCase();
  if (!EXTENSIONES.some((e) => nombre.endsWith(e))) {
    estado.archivo = null; $("archivo").value = ""; $("archivo-info").textContent = "";
    mostrarError([`el archivo «${f.name}» no es .xlsx, .xls ni .csv.`, "Seleccione el archivo de CONVOCATORIAS del OECE en uno de esos formatos."]);
    marcarPaso(1, []); actualizarBotones(); return;
  }
  estado.archivo = f;
  $("archivo-info").replaceChildren("Archivo seleccionado: ", el("strong", { text: f.name }), ` (${fmtTamano(f.size)}). Puede seleccionar otro en cualquier momento.`);
  $("calidad-res").replaceChildren();
  marcarPaso(2, [1]); actualizarBotones();
}

function configurarCarga() {
  const zona = $("zona"), input = $("archivo");
  input.addEventListener("change", () => elegirArchivo(input.files[0]));
  ["dragenter", "dragover"].forEach((t) => zona.addEventListener(t, (e) => { e.preventDefault(); zona.classList.add("arrastrando"); }));
  ["dragleave", "drop"].forEach((t) => zona.addEventListener(t, (e) => { e.preventDefault(); zona.classList.remove("arrastrando"); }));
  zona.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) elegirArchivo(f); });
}

function formulario() { const fd = new FormData(); fd.append("archivo", estado.archivo, estado.archivo.name); return fd; }

/* ---------------- paso 2: calidad ---------------- */
async function verificarCalidad() {
  limpiarError(); actualizarBotones(true);
  const btn = $("btn-calidad"); const original = btn.textContent; btn.textContent = "Verificando…";
  try {
    const q = await pedir("/calidad", { method: "POST", body: formulario() });
    pintarCalidad(q);
    marcarPaso(3, q.aprobado ? [1, 2] : [1]);
  } catch (e) { mostrarError(traducirError(e.status, e.detalle)); }
  finally { btn.textContent = original; actualizarBotones(); }
}

function pintarCalidad(q) {
  const tabla = q.tabla || [];
  const peor = (k) => tabla.reduce((m, f) => Math.max(m, Number(f[k]) || 0), 0);
  const n = tabla.reduce((s, f) => s + (Number(f.n) || 0), 0);
  const filas = [
    ["Convocatorias en fin de semana", peor("fin_de_semana")],
    ["Plazos negativos (presentación de propuestas)", peor("dias_prop_neg")],
    ["Plazos negativos (integración de bases)", peor("dias_bases_neg")],
    ["Convocatorias sin fecha legible", Number(q.pct_sin_fecha_legible) || 0],
  ];
  const cuerpo = el("tbody");
  for (const [nombre, valor] of filas) {
    const ok = valor <= q.umbral;
    cuerpo.append(el("tr", {},
      el("th", { scope: "row", text: nombre }),
      el("td", { class: "num", text: fmtPct(valor) }),
      el("td", { class: "num", text: `≤ ${UMBRAL_TEXTO}` }),
      el("td", {}, el("span", { class: `etiqueta ${ok ? "etiqueta--ok" : "etiqueta--falla"}` }, el("span", { "aria-hidden": "true", text: ok ? "✓" : "✗" }), ok ? "OK" : "Falla"))));
  }
  const t = el("table", { class: "tabla-calidad" },
    el("caption", { text: `Control de fechas (${fmtEntero(n)} convocatorias${tabla.length > 1 ? "; se muestra el peor año" : ""})` }),
    el("thead", {}, el("tr", {}, el("th", { scope: "col", text: "Indicador" }), el("th", { scope: "col", class: "num", text: "Valor" }),
      el("th", { scope: "col", class: "num", text: "Umbral" }), el("th", { scope: "col", text: "Estado" }))), cuerpo);
  const veredicto = el("p", { class: "calidad-veredicto" }, q.aprobado
    ? "Resultado: OK. Las fechas se leyeron correctamente; puede generar el ranking."
    : "Resultado: Falla. El ranking se rechazará hasta usar el archivo original del OECE.");
  $("calidad-res").replaceChildren(t, veredicto);
}

/* ---------------- paso 3: ranking ---------------- */
async function generarRanking() {
  limpiarError();
  const btn = $("btn-ranking"), top = $("top").value;
  actualizarBotones(true); btn.textContent = "Procesando…"; btn.setAttribute("aria-busy", "true");
  $("progreso").hidden = false; $("progreso").classList.remove("listo"); $("progreso-texto").textContent = `Procesando el archivo ${estado.archivo.name}…`;
  const t0 = performance.now();
  try {
    const r = await pedir(`/predecir?top=${encodeURIComponent(top)}`, { method: "POST", body: formulario() });
    const seg = (performance.now() - t0) / 1000;
    estado.filas = r.ranking || []; estado.pagina = 1; estado.orden = { col: "posicion", dir: "asc" }; estado.ultimoTop = top;
    $("buscar").value = "";
    pintarResumen(r, seg); aplicarVista();
    $("resultados").hidden = false; marcarPaso(3, [1, 2, 3]);
    $("progreso").classList.add("listo");
    $("progreso-texto").textContent = `Ranking listo: ${fmtEntero(estado.filas.length)} procesos mostrados en ${seg.toLocaleString("es-PE", { maximumFractionDigits: 1 })} s.`;
    $("t-res").focus();
  } catch (e) {
    $("progreso").hidden = true;
    mostrarError(traducirError(e.status, e.detalle));
  } finally {
    btn.textContent = "Generar ranking"; btn.removeAttribute("aria-busy"); actualizarBotones();
  }
}

function pintarResumen(r, seg) {
  $("kpi-n").replaceChildren(fmtEntero(r.n_procesos), el("small", { text: `se muestran ${fmtEntero(estado.filas.length)}` }));
  const pct = r.n_procesos ? r.n_tipo_proceso_no_visto / r.n_procesos : 0;
  $("kpi-nuevos").replaceChildren(fmtEntero(r.n_tipo_proceso_no_visto), el("small", { text: `${fmtPct(pct, 1)} del archivo; puntaje menos confiable` }));
  $("kpi-corte").textContent = fmtFecha(r.fecha_corte_modelo);
  $("kpi-tiempo").replaceChildren(`${seg.toLocaleString("es-PE", { maximumFractionDigits: 1 })} s`, el("small", { text: "subida, lectura y puntuación" }));
}

/* ---------------- tabla: filtro, orden y paginación ---------------- */
const COLS_NUM = new Set(["posicion", "percentil"]);
const ETIQUETAS = ["Posición", "Código de convocatoria", "Entidad (código)", "Tipo de proceso", "Objeto", "Fecha", "Descripción", "Percentil de riesgo"];
function aplicarVista() {
  const q = $("buscar").value.trim().toLowerCase();
  let v = estado.filas;
  if (q) v = v.filter((f) => [f.codigoconvocatoria, f.codigoentidad, f.descripcion_proceso].some((x) => String(x ?? "").toLowerCase().includes(q)));
  const { col, dir } = estado.orden, s = dir === "asc" ? 1 : -1;
  v = [...v].sort((a, b) => COLS_NUM.has(col)
    ? s * ((Number(a[col]) || 0) - (Number(b[col]) || 0))
    : s * String(a[col] ?? "").localeCompare(String(b[col] ?? ""), "es", { numeric: true }));
  estado.vista = v;
  const paginas = Math.max(1, Math.ceil(v.length / POR_PAGINA));
  estado.pagina = Math.min(estado.pagina, paginas);
  pintarTabla(paginas);
}

function pintarTabla(paginas) {
  const ini = (estado.pagina - 1) * POR_PAGINA, filas = estado.vista.slice(ini, ini + POR_PAGINA);
  const cuerpo = $("cuerpo");
  cuerpo.replaceChildren(...filas.map((f) => {
    const p = Number(f.percentil) || 0;
    const desc = String(f.descripcion_proceso ?? "");
    const tipo = el("td", {}, f.tipoprocesoseleccion ?? "");
    if (f.tipo_proceso_no_visto) tipo.append(" ", el("span", { class: "etiqueta etiqueta--nuevo" }, el("span", { "aria-hidden": "true", text: "⚠" }), "tipo no visto"));
    const celdas = [
      el("td", { class: "num", text: fmtEntero(f.posicion) }),
      el("td", { class: "mono", text: String(f.codigoconvocatoria) }),
      el("td", { class: "mono", text: String(f.codigoentidad) }),
      tipo,
      el("td", { text: f.objetocontractual ?? "" }),
      el("td", { class: "num", text: fmtFecha(f.fecha_convocatoria) }),
      el("td", {}, el("span", { class: "desc", tabindex: "0", title: desc, text: desc })),
      el("td", { class: "num" }, el("span", { class: "percentil" },
        el("span", { class: "barra", "aria-hidden": "true" }, el("span", { style: `width:${Math.max(0, Math.min(100, p))}%` })),
        `${p.toLocaleString("es-PE", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`))];
    celdas.forEach((c, i) => { c.setAttribute("role", "cell"); c.dataset.label = ETIQUETAS[i]; });
    return el("tr", { role: "row" }, ...celdas);
  }));
  const total = estado.vista.length;
  $("conteo").textContent = total === estado.filas.length
    ? `${fmtEntero(total)} procesos en la tabla.`
    : `${fmtEntero(total)} de ${fmtEntero(estado.filas.length)} procesos coinciden con la búsqueda.`;
  $("pag-texto").textContent = total ? `Página ${estado.pagina} de ${paginas} (filas ${fmtEntero(ini + 1)}–${fmtEntero(ini + filas.length)})` : "Sin resultados";
  $("pag-ant").disabled = estado.pagina <= 1;
  $("pag-sig").disabled = estado.pagina >= paginas;
  $("orden-col").value = estado.orden.col; $("orden-dir").value = estado.orden.dir;
  document.querySelectorAll(".tabla thead th").forEach((th) => {
    const c = th.querySelector("button").dataset.col;
    if (c === estado.orden.col) th.setAttribute("aria-sort", estado.orden.dir === "asc" ? "ascending" : "descending");
    else th.removeAttribute("aria-sort");
  });
}

function configurarTabla() {
  document.querySelectorAll(".tabla thead button").forEach((b) => b.addEventListener("click", () => {
    const col = b.dataset.col;
    estado.orden = { col, dir: estado.orden.col === col && estado.orden.dir === "asc" ? "desc" : "asc" };
    estado.pagina = 1; aplicarVista();
  }));
  $("buscar").addEventListener("input", () => { estado.pagina = 1; aplicarVista(); });
  const ordenMovil = () => { estado.orden = { col: $("orden-col").value, dir: $("orden-dir").value }; estado.pagina = 1; aplicarVista(); };
  $("orden-col").addEventListener("change", ordenMovil);
  $("orden-dir").addEventListener("change", ordenMovil);
  $("pag-ant").addEventListener("click", () => { estado.pagina -= 1; aplicarVista(); });
  $("pag-sig").addEventListener("click", () => { estado.pagina += 1; aplicarVista(); });
}

/* ---------------- CSV del resultado mostrado ---------------- */
function descargarCSV() {
  const cols = ["posicion", "codigoconvocatoria", "codigoentidad", "tipoprocesoseleccion", "objetocontractual",
    "fecha_convocatoria", "descripcion_proceso", "puntaje_riesgo", "percentil", "tipo_proceso_no_visto"];
  const esc = (v) => { const s = String(v ?? ""); return /[",\n\r;]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  const lineas = [cols.join(","), ...estado.vista.map((f) => cols.map((c) => esc(f[c])).join(","))];
  const blob = new Blob(["﻿" + lineas.join("\r\n")], { type: "text/csv;charset=utf-8" });
  const a = el("a", { href: URL.createObjectURL(blob), download: `ranking_${(estado.archivo?.name || "convocatorias").replace(/\.[^.]+$/, "")}.csv` });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

/* ---------------- inicio ---------------- */
document.addEventListener("DOMContentLoaded", () => {
  configurarCarga(); configurarTabla();
  $("btn-calidad").addEventListener("click", verificarCalidad);
  $("btn-ranking").addEventListener("click", generarRanking);
  $("btn-csv").addEventListener("click", descargarCSV);
  consultarSalud();
});
