// DATOS DE DEMOSTRACIÓN. Todo lo de este archivo es inventado para mostrar la interfaz.
// Cuando exista la API (FastAPI), este módulo se reemplaza por llamadas a ella
// manteniendo las mismas funciones exportadas.

import { reactive } from "vue";

export const RESTAURANTE = "Restaurante X";

// Predicciones del modelo real (backend). Si está vacío, se usa la fórmula de demostración.
export const MODELO = reactive({ estado: "cargando", dias: {}, clima: {}, info: null });
export const HOY = "2026-12-14"; // lunes: primer día pronosticado (las ventas de demostración llegan al 13-dic)

// ---------- calendario ----------
// Festivos de Colombia (Ley Emiliani ya aplicada) en el rango que usa la demo.
export const FESTIVOS = {
  "2026-10-12": "Día de la Raza",
  "2026-11-02": "Todos los Santos",
  "2026-11-16": "Independencia de Cartagena",
  "2026-12-08": "Inmaculada Concepción",
  "2026-12-25": "Navidad",
};

// Calendario académico de ejemplo de la Universidad de Pamplona (no oficial).
export const PERIODOS = [
  { id: "clases", nombre: "Clases", desde: "2026-08-03", hasta: "2026-12-06" },
  { id: "parciales", nombre: "Exámenes finales", desde: "2026-12-07", hasta: "2026-12-19" },
  { id: "vacaciones", nombre: "Vacaciones", desde: "2026-12-20", hasta: "2027-01-24" },
];

// Eventos locales registrados por el administrador.
export const EVENTOS = [
  { fecha: "2026-12-04", nombre: "Feria artesanal en el parque principal", efecto: 0.12 },
  { fecha: "2026-11-19", nombre: "Paro de transporte", efecto: -0.3 },
];

// ---------- utilidades de fecha (sin zona horaria) ----------
export const parse = (iso) => { const [y, m, d] = iso.split("-").map(Number); return new Date(Date.UTC(y, m - 1, d)); };
export const iso = (date) => date.toISOString().slice(0, 10);
export const addDays = (isoDate, n) => { const d = parse(isoDate); d.setUTCDate(d.getUTCDate() + n); return iso(d); };
export const weekday = (isoDate) => (parse(isoDate).getUTCDay() + 6) % 7; // 0 = lunes … 6 = domingo
export const periodoDe = (isoDate) => PERIODOS.find((p) => isoDate >= p.desde && isoDate <= p.hasta) || null;
export const eventoDe = (isoDate) => EVENTOS.find((e) => e.fecha === isoDate) || null;

// Generador pseudoaleatorio determinista para que la demo siempre muestre lo mismo.
function rng(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}
const hash = (str) => [...str].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);

// ---------- clima de ejemplo (Pamplona: fresco y lluvioso) ----------
export function climaDe(isoDate) {
  if (MODELO.clima[isoDate]) return MODELO.clima[isoDate];
  const r = rng(hash("clima" + isoDate));
  const lluviaBase = [0, 0, 2, 6, 12, 18][Math.floor(r() * 6)];
  const lluvia = Math.round(lluviaBase * (0.6 + r() * 0.8));
  const temp = Math.round((13.5 + r() * 4 - lluvia * 0.08) * 10) / 10;
  return { lluvia, temp, tipo: lluvia >= 8 ? "lluvia" : lluvia > 0 ? "llovizna" : r() > 0.5 ? "nublado" : "sol" };
}

// ---------- menú, insumos y recetas ----------
export const INSUMOS = {
  arroz: { nombre: "Arroz", unidad: "kg", grupo: "Granos y secos" },
  papa: { nombre: "Papa pastusa", unidad: "kg", grupo: "Verduras y tubérculos" },
  pollo: { nombre: "Pechuga de pollo", unidad: "kg", grupo: "Proteínas" },
  res: { nombre: "Carne de res", unidad: "kg", grupo: "Proteínas" },
  cerdo: { nombre: "Costilla de cerdo", unidad: "kg", grupo: "Proteínas" },
  carne_molida: { nombre: "Carne molida", unidad: "kg", grupo: "Proteínas" },
  maiz_peto: { nombre: "Maíz peto", unidad: "kg", grupo: "Granos y secos" },
  frijol: { nombre: "Fríjol", unidad: "kg", grupo: "Granos y secos" },
  platano: { nombre: "Plátano maduro", unidad: "und", grupo: "Verduras y tubérculos" },
  tomate: { nombre: "Tomate", unidad: "kg", grupo: "Verduras y tubérculos" },
  cebolla: { nombre: "Cebolla larga", unidad: "kg", grupo: "Verduras y tubérculos" },
  lechuga: { nombre: "Lechuga", unidad: "und", grupo: "Verduras y tubérculos" },
  pan: { nombre: "Pan de hamburguesa", unidad: "und", grupo: "Panadería y lácteos" },
  queso: { nombre: "Queso campesino", unidad: "kg", grupo: "Panadería y lácteos" },
  harina_arepa: { nombre: "Harina para arepa", unidad: "kg", grupo: "Granos y secos" },
  pasta: { nombre: "Pasta para sopa", unidad: "kg", grupo: "Granos y secos" },
  aguacate: { nombre: "Aguacate", unidad: "und", grupo: "Verduras y tubérculos" },
};

// base = porciones de un día laboral de clases con buen clima; error = error típico del modelo (porciones)
export const PLATOS = [
  { id: "ejecutivo", nombre: "Almuerzo ejecutivo", categoria: "Almuerzos", precio: 16000, base: 62, error: 6, k: 1.0, lluvia: 0.02,
    receta: { arroz: 0.09, frijol: 0.06, pollo: 0.12, platano: 0.5, tomate: 0.03, aguacate: 0.25 } },
  { id: "sopa", nombre: "Sopa de pasta", categoria: "Sopas", precio: 7000, base: 34, error: 5, k: 0.8, lluvia: 0.22,
    receta: { pasta: 0.05, papa: 0.08, res: 0.04, cebolla: 0.02 } },
  { id: "mute", nombre: "Mute santandereano", categoria: "Sopas", precio: 14000, base: 18, error: 4, k: 0.6, lluvia: 0.28,
    receta: { maiz_peto: 0.07, cerdo: 0.1, papa: 0.08, frijol: 0.03 } },
  { id: "pechuga", nombre: "Pechuga a la plancha", categoria: "Platos fuertes", precio: 19000, base: 24, error: 4, k: 1.0, lluvia: -0.06,
    receta: { pollo: 0.22, papa: 0.12, lechuga: 0.15, tomate: 0.04 } },
  { id: "carne", nombre: "Carne asada", categoria: "Platos fuertes", precio: 22000, base: 20, error: 4, k: 1.0, lluvia: -0.05,
    receta: { res: 0.22, papa: 0.12, platano: 0.5, aguacate: 0.25 } },
  { id: "hamburguesa", nombre: "Hamburguesa clásica", categoria: "Comida rápida", precio: 15000, base: 28, error: 6, k: 1.2, lluvia: -0.1, viernes: 0.35,
    receta: { pan: 1, carne_molida: 0.15, queso: 0.03, lechuga: 0.1, tomate: 0.03 } },
  { id: "arepa", nombre: "Arepa rellena", categoria: "Comida rápida", precio: 9000, base: 30, error: 5, k: 1.0, lluvia: 0.0,
    receta: { harina_arepa: 0.12, queso: 0.05, pollo: 0.05 } },
];

// Factores del modelo de demostración: cómo cambia la demanda frente al día base.
const DIA = [0.0, 0.02, 0.0, 0.05, 0.12, 0.08, -0.4]; // lun … dom
const DIA_NOMBRE = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"];
const PERIODO = { clases: 0.0, parciales: -0.08, vacaciones: -0.38 };

/**
 * Predicción de demostración para un plato y una fecha.
 * Devuelve unidades esperadas, rango, porciones sugeridas y las razones (factores con su peso).
 */
export function prediccion(plato, fecha) {
  const real = MODELO.dias[fecha]?.[plato.id];
  if (real) return real;
  const razones = [];
  const add = (pct, texto, tipo) => { if (Math.abs(pct) >= 0.03) razones.push({ pct, texto, tipo }); };

  const wd = weekday(fecha);
  let diaPct = DIA[wd];
  if (wd === 4 && plato.viernes) diaPct += plato.viernes;
  add(diaPct, DIA_NOMBRE[wd][0].toUpperCase() + DIA_NOMBRE[wd].slice(1), "dia");

  const per = periodoDe(fecha);
  if (per) add(PERIODO[per.id] ?? 0, per.nombre + " en la U", per.id);

  if (FESTIVOS[fecha]) add(-0.45, "Festivo: " + FESTIVOS[fecha], "festivo");

  const c = climaDe(fecha);
  if (c.lluvia >= 4) add(plato.lluvia * Math.min(1, c.lluvia / 12), `Lluvia (${c.lluvia} mm)`, "clima");

  const ev = eventoDe(fecha);
  if (ev) add(ev.efecto, ev.nombre, "evento");

  const factor = razones.reduce((f, r) => f * (1 + r.pct), 1);
  const ruido = 1 + (rng(hash(plato.id + fecha))() - 0.5) * 0.06;
  const esperado = Math.max(0, plato.base * factor * ruido);
  const error = plato.error * Math.max(0.5, factor);
  const sugerido = Math.ceil(esperado + plato.k * error);
  razones.sort((a, b) => Math.abs(b.pct) - Math.abs(a.pct));
  return {
    platoId: plato.id,
    fecha,
    esperado: Math.round(esperado),
    bajo: Math.max(0, Math.round(esperado - 1.28 * error)),
    alto: Math.round(esperado + 1.28 * error),
    sugerido,
    razones,
  };
}

/** Los 7 días que empiezan en `desde` con su contexto y totales. */
export function semana(desde = HOY) {
  return Array.from({ length: 7 }, (_, i) => {
    const fecha = addDays(desde, i);
    const preds = PLATOS.map((p) => prediccion(p, fecha));
    return {
      fecha,
      dia: weekday(fecha),
      festivo: FESTIVOS[fecha] || null,
      periodo: periodoDe(fecha),
      evento: eventoDe(fecha),
      clima: climaDe(fecha),
      total: preds.reduce((s, p) => s + p.sugerido, 0),
      preds,
    };
  });
}

// ---------- historia para indicadores ----------
// Octubre = línea base (planeación por intuición). Noviembre (desde el 3) = piloto con el sistema.
export const INICIO_PILOTO = "2026-11-03";
export function historia(desde = "2026-10-01", hasta = addDays(HOY, -1)) {
  const out = [];
  for (let f = desde; f <= hasta; f = addDays(f, 1)) {
    const r = rng(hash("hist" + f));
    const piloto = f >= INICIO_PILOTO;
    const cerrado = weekday(f) === 6 && r() < 0.5; // algunos domingos no abre
    if (cerrado) { out.push({ fecha: f, cerrado: true }); continue; }
    const preparadas = Math.round(150 + r() * 70);
    const desperdicioPct = piloto ? 0.06 + r() * 0.07 : 0.11 + r() * 0.1;
    const desechadas = Math.round(preparadas * desperdicioPct);
    const agotados = piloto ? (r() < 0.75 ? 0 : 1) : Math.floor(r() * 3.2);
    const vendidas = preparadas - desechadas;
    const wape = piloto ? 0.13 + r() * 0.08 : 0.22 + r() * 0.1;
    out.push({ fecha: f, cerrado: false, piloto, preparadas, desechadas, vendidas, agotados, wape });
  }
  return out;
}

// ---------- modelos (resultado de la última selección) ----------
export const MODELOS = [
  { id: "ingenuo", nombre: "Ingenuo estacional", tipo: "Línea base", mae: 6.8, rmse: 9.1, wape: 0.241 },
  { id: "ridge", nombre: "Regresión lineal (Ridge)", tipo: "Regresión", mae: 5.3, rmse: 7.0, wape: 0.187 },
  { id: "rf", nombre: "Bosque aleatorio", tipo: "Árboles", mae: 4.8, rmse: 6.4, wape: 0.169, activo: true },
  { id: "sarima", nombre: "SARIMA", tipo: "Serie de tiempo", mae: 5.6, rmse: 7.5, wape: 0.198 },
  { id: "prophet", nombre: "Prophet", tipo: "Serie de tiempo", mae: 5.0, rmse: 6.7, wape: 0.176 },
];
export const VERSION_MODELO = { version: "v2026.11", algoritmo: "Bosque aleatorio", entrenado: "2026-11-01", proximo: "2026-12-01" };

export const USUARIOS = [
  { nombre: "Administración", rol: "Administrador", correo: "admin@restaurante-x.demo" },
  { nombre: "Cocina", rol: "Jefe de cocina", correo: "cocina@restaurante-x.demo" },
];
