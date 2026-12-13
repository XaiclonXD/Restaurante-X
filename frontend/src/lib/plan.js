import { PLATOS, INSUMOS, prediccion, addDays } from "../data/demo.js";
import { ajusteDe } from "../store.js";

/** Porciones finales del plan: sugerido por el modelo + ajuste manual (si lo hay). */
export function porcionesPlan(platoId, fecha) {
  const plato = PLATOS.find((p) => p.id === platoId);
  const pred = prediccion(plato, fecha);
  const aj = ajusteDe(fecha, platoId);
  return { pred, ajuste: aj, final: Math.max(0, pred.sugerido + (aj?.delta || 0)) };
}

/** Plan completo de un día. */
export const planDelDia = (fecha) => PLATOS.map((p) => ({ plato: p, ...porcionesPlan(p.id, fecha) }));

/**
 * Lista de compras para `dias` días desde `desde`:
 * porciones del plan × cantidad de cada insumo por porción (receta), agrupado por grupo.
 */
export function listaCompras(desde, dias) {
  const tot = {};
  const fechas = Array.from({ length: dias }, (_, i) => addDays(desde, i));
  for (const f of fechas) {
    for (const { plato, final } of planDelDia(f)) {
      for (const [ins, qty] of Object.entries(plato.receta)) {
        tot[ins] ??= { id: ins, ...INSUMOS[ins], cantidad: 0, platos: new Set() };
        tot[ins].cantidad += qty * final;
        tot[ins].platos.add(plato.nombre);
      }
    }
  }
  const grupos = {};
  for (const it of Object.values(tot)) (grupos[it.grupo] ??= []).push({ ...it, platos: [...it.platos] });
  for (const g of Object.values(grupos)) g.sort((a, b) => a.nombre.localeCompare(b.nombre, "es"));
  return { fechas, grupos };
}

/** Frase corta que explica una predicción: "Más por la lluvia (+22 %), menos por exámenes (−8 %)." */
export function fraseRazones(razones) {
  const tema = (r) => (r.tipo === "dia" ? `ser ${r.texto.toLowerCase()}` : r.texto.charAt(0).toLowerCase() + r.texto.slice(1));
  const fmt = (r) => `${tema(r)} (${r.pct > 0 ? "+" : "−"}${Math.round(Math.abs(r.pct) * 100)} %)`;
  const sube = razones.filter((r) => r.pct > 0).slice(0, 2).map(fmt);
  const baja = razones.filter((r) => r.pct < 0).slice(0, 2).map(fmt);
  if (!sube.length && !baja.length) return "Día típico: no hay nada que mueva la demanda.";
  const partes = [];
  if (sube.length) partes.push(`Se vende más por ${sube.join(" y ")}`);
  if (baja.length) partes.push(`${sube.length ? "menos" : "Se vende menos"} por ${baja.join(" y ")}`);
  return partes.join(", ") + ".";
}
