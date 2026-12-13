<script setup>
// Lista de compras: lo que hay que comprar para los próximos N días a partir del día
// seleccionado. Se lee como la hoja de notas del calendario: grupos de insumos con
// casillas para ir marcando lo comprado. Porciones del plan × receta (lib/plan.js).
import { computed } from "vue";
import { Download, Printer, Check, RotateCcw, CircleCheck, Info } from "lucide-vue-next";
import { store } from "../store.js";
import { semana } from "../data/demo.js";
import { listaCompras } from "../lib/plan.js";
import { fechaLarga, cantidad, n, n1 } from "../lib/format.js";
import WeekStrip from "../components/WeekStrip.vue";

const ORDEN_GRUPOS = ["Proteínas", "Verduras y tubérculos", "Granos y secos", "Panadería y lácteos"];
const HORIZONTES = [1, 2, 3, 4, 5, 6, 7];

const dias = computed(() => semana(store.fecha));
const lista = computed(() => listaCompras(store.fecha, store.horizonte));

const grupos = computed(() => {
  const g = lista.value.grupos;
  const pos = (k) => { const i = ORDEN_GRUPOS.indexOf(k); return i === -1 ? 99 : i; };
  return Object.keys(g)
    .sort((a, b) => pos(a) - pos(b) || a.localeCompare(b, "es"))
    .map((nombre) => ({ nombre, items: g[nombre].filter((it) => it.cantidad > 0) }))
    .filter((grp) => grp.items.length);
});

const items = computed(() => grupos.value.flatMap((g) => g.items));
const total = computed(() => items.value.length);
const hechos = computed(() => items.value.filter((it) => store.comprados[it.id]).length);
const terminado = computed(() => total.value > 0 && hechos.value === total.value);
const compradosEn = (grp) => grp.items.filter((it) => store.comprados[it.id]).length;

const capital = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const plural = (x, uno, varios) => `${n(x)} ${x === 1 ? uno : varios}`;

const rango = computed(() => {
  const { fechas } = lista.value;
  const ini = fechas[0];
  const fin = fechas[fechas.length - 1];
  const nd = plural(fechas.length, "día", "días");
  if (fechas.length === 1) return `${capital(fechaLarga(ini))} · ${nd}`;
  return `Del ${fechaLarga(ini)} al ${fechaLarga(fin)} · ${nd}`;
});

function toggle(id, ev) {
  if (ev.target.checked) store.comprados[id] = true;
  else delete store.comprados[id];
}
function desmarcarTodo() {
  for (const it of items.value) delete store.comprados[it.id];
}

// Misma regla de redondeo que cantidad() de format.js, pero sin la unidad (va en su columna).
const cantidadCsv = (x, unidad) => (unidad === "kg" ? n1(Math.ceil(x * 10) / 10) : String(Math.ceil(x)));
const celda = (v) => {
  const s = String(v);
  return /[";\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};
function exportarCsv() {
  const filas = [["grupo", "insumo", "cantidad", "unidad", "comprado"]];
  for (const g of grupos.value) {
    for (const it of g.items) {
      filas.push([g.nombre, it.nombre, cantidadCsv(it.cantidad, it.unidad), it.unidad, store.comprados[it.id] ? "sí" : "no"]);
    }
  }
  const texto = "﻿" + filas.map((f) => f.map(celda).join(";")).join("\r\n") + "\r\n";
  const blob = new Blob([texto], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `lista-compras-${store.fecha}-${store.horizonte}d.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
const imprimir = () => window.print();
</script>

<template>
  <div class="compras">
    <section class="sheet head" aria-labelledby="titulo-compras">
      <div class="head__top">
        <div class="head__title">
          <h1 id="titulo-compras">Lista de compras</h1>
          <p class="rango">{{ rango }}</p>
        </div>
        <div class="acciones no-print">
          <button type="button" class="btn" @click="exportarCsv" :disabled="!total">
            <Download :size="18" :stroke-width="2.2" aria-hidden="true" />
            Exportar CSV
          </button>
          <button type="button" class="btn btn--primary" @click="imprimir" :disabled="!total">
            <Printer :size="18" :stroke-width="2.2" aria-hidden="true" />
            Imprimir
          </button>
        </div>
      </div>

      <div class="horizonte no-print">
        <span id="lbl-horizonte" class="horizonte__label">Días a cubrir</span>
        <div class="seg" role="group" aria-labelledby="lbl-horizonte">
          <button
            v-for="h in HORIZONTES"
            :key="h"
            type="button"
            class="seg__btn"
            :class="{ 'is-on': h === store.horizonte, 'in-range': h < store.horizonte }"
            :aria-pressed="h === store.horizonte"
            :aria-label="plural(h, 'día', 'días')"
            @click="store.horizonte = h"
          >
            <span class="num">{{ h }}</span>
          </button>
        </div>
        <span class="horizonte__valor">{{ plural(store.horizonte, "día", "días") }} desde el día marcado</span>
      </div>

      <div class="semana no-print">
        <WeekStrip :days="dias" v-model="store.fecha" :range="store.horizonte" :show-total="false" />
      </div>
    </section>

    <section class="sheet notas" aria-labelledby="titulo-notas">
      <h2 id="titulo-notas" class="sr-only">Insumos por grupo</h2>
      <div class="notas__bar">
        <p class="progreso" aria-live="polite">
          <span class="num">{{ n(hechos) }}</span> de <span class="num">{{ n(total) }}</span>
          {{ total === 1 ? "insumo comprado" : "insumos comprados" }}
        </p>
        <button type="button" class="btn btn--small no-print" @click="desmarcarTodo" :disabled="!hechos">
          <RotateCcw :size="16" :stroke-width="2.2" aria-hidden="true" />
          Desmarcar todo
        </button>
      </div>

      <p class="ayuda">
        <Info :size="16" :stroke-width="2.2" aria-hidden="true" class="ayuda__icon" />
        <span>
          Porciones previstas × cantidad por porción de cada receta. Incluye los ajustes manuales del plan.
          <span class="demo">Cantidades calculadas con datos de demostración.</span>
        </span>
      </p>

      <p v-if="terminado" class="listo" role="status">
        <CircleCheck :size="22" :stroke-width="2.2" aria-hidden="true" />
        <span>Todo comprado para {{ store.horizonte === 1 ? "este día" : `estos ${n(store.horizonte)} días` }}.</span>
      </p>

      <p v-if="!total" class="vacio">
        No hay insumos que comprar para estos días: el plan no prevé porciones.
      </p>

      <div v-else class="grupos">
        <section v-for="(g, gi) in grupos" :key="g.nombre" class="grupo" :aria-labelledby="'grupo-' + gi">
          <header class="grupo__head">
            <h2 :id="'grupo-' + gi">{{ g.nombre }}</h2>
            <span class="grupo__cuenta muted">{{ n(compradosEn(g)) }} de {{ n(g.items.length) }}</span>
          </header>
          <ul class="items" role="list">
            <li v-for="it in g.items" :key="it.id" class="item" :class="{ 'is-done': store.comprados[it.id] }">
              <label class="item__row">
                <span class="check">
                  <input
                    type="checkbox"
                    class="check__input"
                    :checked="!!store.comprados[it.id]"
                    @change="toggle(it.id, $event)"
                  />
                  <Check class="check__mark" :size="18" :stroke-width="3" aria-hidden="true" />
                </span>
                <span class="item__txt">
                  <span class="item__nombre">{{ it.nombre }}<span class="sr-only">, {{ cantidad(it.cantidad, it.unidad) }}</span></span>
                  <span class="item__para">Para: {{ it.platos.join(", ") }}</span>
                </span>
                <span class="item__qty num" aria-hidden="true">{{ cantidad(it.cantidad, it.unidad) }}</span>
              </label>
            </li>
          </ul>
        </section>
      </div>
    </section>
  </div>
</template>

<style scoped>
.compras { display: grid; gap: var(--s-5); }

/* cabecera de la hoja */
.head { padding: var(--s-6) var(--s-6) var(--s-5); display: grid; gap: var(--s-5); }
.head__top { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: var(--s-4); }
.head__title h1 { font-size: var(--t-3xl); line-height: 0.95; }
.rango { margin-top: var(--s-2); font-size: var(--t-lg); color: var(--ink-2); }
.acciones { display: flex; gap: var(--s-3); flex-wrap: wrap; }

/* control de horizonte: casillas de día impresas */
.horizonte { display: flex; flex-wrap: wrap; align-items: center; gap: var(--s-3) var(--s-4); }
.horizonte__label { font-size: var(--t-sm); font-weight: 700; color: var(--ink-2); }
.horizonte__valor { font-size: var(--t-sm); color: var(--ink-3); }
.seg { display: inline-grid; grid-template-columns: repeat(7, 48px); border: 2px solid var(--rule-strong); background: var(--sheet); }
.seg__btn {
  height: 48px; border: 0; background: var(--sheet); cursor: pointer; padding: 0;
  display: grid; place-items: center; transition: background 160ms var(--ease-out), color 160ms var(--ease-out);
}
.seg__btn + .seg__btn { border-left: 1px solid var(--rule); }
.seg__btn .num { font-size: 1.6rem; line-height: 1; }
.seg__btn:hover { background: var(--sheet-2); }
.seg__btn.in-range { background: var(--action-tint); }
.seg__btn.is-on { background: var(--ink); color: var(--sheet); }
.seg__btn:focus-visible { position: relative; z-index: 1; }

/* hoja de notas */
.notas { padding: var(--s-5) var(--s-6) var(--s-6); }
.notas__bar {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--s-3);
  padding-bottom: var(--s-3); border-bottom: 2px solid var(--rule-strong);
}
.progreso { font-size: var(--t-lg); color: var(--ink-2); }
.progreso .num { font-size: var(--t-xl); color: var(--ink); }
.ayuda { display: flex; gap: var(--s-2); align-items: flex-start; margin-top: var(--s-3); font-size: var(--t-sm); color: var(--ink-3); max-width: 72ch; }
.ayuda__icon { flex: none; margin-top: 3px; }
.demo { font-weight: 700; color: var(--ink-2); }
.listo {
  display: flex; align-items: center; gap: var(--s-2); margin-top: var(--s-4); padding: var(--s-3) var(--s-4);
  background: var(--ok-tint); color: var(--ok); border: 1.5px solid var(--ok); border-radius: var(--r-sm);
  font-family: var(--f-display); font-weight: 700; font-size: var(--t-lg);
}
.vacio { margin-top: var(--s-5); color: var(--ink-2); }

.grupos { columns: 2; column-gap: var(--s-7); margin-top: var(--s-5); }
.grupo { break-inside: avoid; margin-bottom: var(--s-6); }
.grupo__head {
  display: flex; align-items: baseline; justify-content: space-between; gap: var(--s-3);
  padding-bottom: var(--s-1); border-bottom: 2px solid var(--rule-strong);
}
.grupo__head h2 { font-size: var(--t-xl); }
.grupo__cuenta { font-size: var(--t-sm); }

.items { list-style: none; margin: 0; padding: 0; }
.item { border-bottom: 1px solid var(--rule); }
.item__row {
  display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: var(--s-3);
  padding: var(--s-2) var(--s-1); cursor: pointer; min-height: 56px;
}
.item__row:hover { background: #fafbfc; }

.check { position: relative; width: 24px; height: 24px; flex: none; }
.check__input {
  appearance: none; -webkit-appearance: none; margin: 0; width: 24px; height: 24px; cursor: pointer;
  border: 2px solid var(--ink); border-radius: var(--r-sm); background: var(--sheet);
}
.check__input:checked { background: var(--ink); }
.check__input:focus-visible { outline: 3px solid var(--action); outline-offset: 2px; }
.check__mark { position: absolute; inset: 3px; color: var(--sheet); pointer-events: none; opacity: 0; }
.check__input:checked + .check__mark { opacity: 1; }

.item__txt { display: grid; gap: 1px; min-width: 0; }
.item__nombre { font-weight: 700; font-size: var(--t-md); }
.item__para { font-size: var(--t-sm); color: var(--ink-3); }
.item__qty { font-size: var(--t-xl); line-height: 1; text-align: right; white-space: nowrap; }

.is-done .item__nombre, .is-done .item__qty { text-decoration: line-through; text-decoration-thickness: 2px; color: var(--ink-3); }
.is-done .check__input { background: var(--ink-3); border-color: var(--ink-3); }

@media (max-width: 1000px) {
  .grupos { columns: 1; }
}
@media (max-width: 900px) {
  .head, .notas { padding-left: var(--s-4); padding-right: var(--s-4); }
  .head__title h1 { font-size: var(--t-2xl); }
  .seg { grid-template-columns: repeat(7, 44px); }
  .seg__btn { height: 44px; }
}
</style>

<style>
/* Impresión: una lista limpia en blanco y negro, con casillas para marcar a mano. */
@media print {
  @page { margin: 14mm; }
  body { background: #fff !important; color: #000 !important; }
  .band, .skip, .compras .no-print { display: none !important; }
  .page { padding: 0 !important; max-width: none !important; }
  .compras { gap: 0 !important; }
  .compras .sheet { box-shadow: none !important; padding: 0 !important; }
  .compras .head { padding-bottom: 12px !important; }
  .compras *, .compras *::before, .compras *::after { color: #000 !important; background: transparent !important; }
  .compras .head__title h1 { font-size: 26pt !important; }
  .compras .rango { font-size: 12pt !important; }
  .compras .notas__bar, .compras .grupo__head { border-bottom-color: #000 !important; }
  .compras .listo { border-color: #000 !important; }
  .compras .item { border-bottom-color: #999 !important; break-inside: avoid; }
  .compras .item__row { min-height: 0 !important; padding: 4px 0 !important; }
  .compras .check__input { border-color: #000 !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .compras .check__input:checked { background: #000 !important; }
  .compras .check__input:checked + .check__mark { color: #fff !important; }
  .compras .grupos { columns: 2 !important; }
  .compras .item__qty { font-size: 14pt !important; }
}
</style>
