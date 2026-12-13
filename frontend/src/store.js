// Estado compartido de la interfaz (sin backend). Se guarda en el navegador para que
// los ajustes y cierres de la demo no se pierdan al recargar.
import { reactive, watch } from "vue";
import { HOY } from "./data/demo.js";

const KEY = "restaurante-x-demo-v1";
function load() {
  try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; }
}
const saved = load();

export const store = reactive({
  fecha: HOY,                       // día seleccionado en el calendario
  rol: saved.rol || "Administrador", // "Administrador" | "Jefe de cocina"
  ajustes: saved.ajustes || {},     // { "2026-11-30|sopa": { delta: 4, motivo: "Reserva grupo" } }
  cierres: saved.cierres || {},     // { "2026-11-30": { sopa: { preparadas, vendidas, desechadas, agotado } } }
  comprados: saved.comprados || {}, // { "papa": true }
  horizonte: saved.horizonte || 3,  // días que cubre la lista de compras
});

watch(
  () => ({ rol: store.rol, ajustes: store.ajustes, cierres: store.cierres, comprados: store.comprados, horizonte: store.horizonte }),
  (v) => { try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* almacenamiento no disponible */ } },
  { deep: true },
);

export const ajusteDe = (fecha, platoId) => store.ajustes[`${fecha}|${platoId}`] || null;
export function setAjuste(fecha, platoId, delta, motivo) {
  const k = `${fecha}|${platoId}`;
  if (!delta) delete store.ajustes[k];
  else store.ajustes[k] = { delta, motivo: motivo || "" };
}
export function resetDemo() {
  store.ajustes = {}; store.cierres = {}; store.comprados = {}; store.horizonte = 3;
}
