<script setup>
// Hoja de un mes del calendario de pared, lunes a domingo. Cada día impreso muestra
// su número (rojo si es domingo o festivo), el % desechado como fondo de calor y como
// texto, los platos agotados, "Cerrado" o nada si no hay registro. Al pasar el puntero
// o enfocar el día aparece la ficha con el detalle del cierre.
import { computed } from "vue";
import { Ban } from "lucide-vue-next";
import { FESTIVOS, weekday, periodoDe } from "../../data/demo.js";
import { fechaLarga, pct, n, diaCorto } from "../../lib/format.js";
import { paso } from "./heat.js";

const props = defineProps({
  anio: { type: Number, required: true },
  mes: { type: Number, required: true },       // 1 … 12
  nombre: { type: String, required: true },    // "Octubre"
  nota: { type: String, default: "" },         // línea bajo el nombre del mes
  registros: { type: Object, required: true }, // { "2026-10-01": registro }
});

const pad = (x) => String(x).padStart(2, "0");
const semanas = computed(() => {
  const primero = `${props.anio}-${pad(props.mes)}-01`;
  const diasMes = new Date(Date.UTC(props.anio, props.mes, 0)).getUTCDate();
  const celdas = Array.from({ length: weekday(primero) }, () => null);
  for (let d = 1; d <= diasMes; d++) {
    const fecha = `${props.anio}-${pad(props.mes)}-${pad(d)}`;
    const wd = weekday(fecha);
    const r = props.registros[fecha] || null;
    celdas.push({
      fecha, dia: d, wd,
      rojo: wd === 6 || !!FESTIVOS[fecha],
      festivo: FESTIVOS[fecha] || null,
      periodo: periodoDe(fecha),
      r,
      desp: r && !r.cerrado && r.preparadas ? r.desechadas / r.preparadas : null,
    });
  }
  while (celdas.length % 7) celdas.push(null);
  return Array.from({ length: celdas.length / 7 }, (_, i) => celdas.slice(i * 7, i * 7 + 7));
});

const id = (fecha) => `tip-${fecha}`;
</script>

<template>
  <section class="mes">
    <header class="mes__head">
      <h3 class="mes__name"><span>{{ nombre }}</span> <span class="mes__year">{{ anio }}</span></h3>
      <p v-if="nota" class="mes__nota">{{ nota }}</p>
    </header>

    <table class="cal">
      <caption class="sr-only">{{ nombre }} {{ anio }}: porcentaje desechado y platos agotados por día</caption>
      <thead>
        <tr>
          <th v-for="wd in 7" :key="wd" scope="col" class="caps" :class="{ red: wd === 7 }">{{ diaCorto(wd - 1) }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(sem, si) in semanas" :key="si">
          <td v-for="(c, ci) in sem" :key="ci" :class="{ vacio: !c }">
            <div v-if="c" class="day" :class="{ 'has-data': c.r }" :tabindex="c.r ? 0 : undefined"
              :aria-describedby="c.r ? id(c.fecha) : undefined">
              <span class="strip" :class="c.periodo ? 'p-' + c.periodo.id : ''" aria-hidden="true"></span>
              <span class="top">
                <span class="num dnum" :class="{ red: c.rojo }">{{ c.dia }}</span>
                <span v-if="c.r && c.r.piloto" class="pilot" aria-hidden="true" title="Con el sistema"></span>
              </span>
              <span v-if="c.r && c.r.cerrado" class="closed">Cerrado</span>
              <span v-else-if="c.desp !== null" class="heat" :class="'h' + paso(c.desp)">
                <span class="hp">{{ pct(c.desp, 0) }}</span>
                <span v-if="c.r.agotados > 0" class="sold">
                  <Ban :size="12" :stroke-width="2.6" aria-hidden="true" />{{ c.r.agotados }}
                </span>
              </span>

              <span v-if="c.r" :id="id(c.fecha)" role="tooltip" class="tip" :class="{ 'tip--l': ci < 2, 'tip--r': ci > 4 }">
                <strong class="tip__date">{{ fechaLarga(c.fecha) }}</strong>
                <span class="tip__ctx">
                  {{ c.r.cerrado ? "Cerrado" : c.r.piloto ? "Con el sistema" : "Línea base" }}<template v-if="c.festivo"> · Festivo: {{ c.festivo }}</template>
                </span>
                <template v-if="!c.r.cerrado">
                  <span class="tip__row"><span>Preparadas</span><span class="num">{{ n(c.r.preparadas) }}</span></span>
                  <span class="tip__row"><span>Desechadas</span><span class="num">{{ n(c.r.desechadas) }} ({{ pct(c.desp) }})</span></span>
                  <span class="tip__row"><span>Platos agotados</span><span class="num">{{ n(c.r.agotados) }}</span></span>
                  <span class="tip__row"><span>Error de planeación (WAPE)</span><span class="num">{{ c.r.wape == null ? "—" : pct(c.r.wape) }}</span></span>
                  <span v-if="c.r.propio" class="tip__ctx">Cierre guardado en esta demo</span>
                </template>
              </span>
            </div>
          </td>
        </tr>
      </tbody>
    </table>
  </section>
</template>

<style scoped>
.mes { min-width: 0; }
.mes__head { display: flex; align-items: baseline; justify-content: space-between; gap: var(--s-4); flex-wrap: wrap;
  padding-bottom: var(--s-2); border-bottom: 3px solid var(--rule-strong); }
.mes__name { font-size: var(--t-2xl); text-transform: uppercase; letter-spacing: 0.02em; }
.mes__year { color: var(--ink-3); }
.mes__nota { font-size: var(--t-sm); color: var(--ink-2); }

.cal { width: 100%; border-collapse: collapse; table-layout: fixed; }
.cal th { font-size: var(--t-xs); color: var(--ink-2); text-align: left; padding: var(--s-2) var(--s-2) var(--s-1); }
.cal th.red { color: var(--festivo); }
.cal td { border: 1px solid var(--rule); padding: 0; height: 84px; vertical-align: top; }
.cal td.vacio { background: var(--sheet-2); }

.day { position: relative; height: 100%; min-height: 84px; display: flex; flex-direction: column; outline-offset: -3px; }
.day.has-data { cursor: default; }
.strip { display: block; height: 4px; }
.p-clases { background: var(--p-clases); }
.p-parciales { background: var(--p-parciales); }
.p-vacaciones { background: var(--p-vacaciones); }
.top { display: flex; justify-content: space-between; align-items: flex-start; padding: 2px var(--s-2) 0; }
.dnum { font-size: 1.6rem; line-height: 1; }
.dnum.red { color: var(--festivo); }
/* esquina doblada: día del piloto con el sistema */
.pilot { width: 0; height: 0; margin-top: 2px; border-style: solid; border-width: 0 12px 12px 0; border-color: transparent var(--ink) transparent transparent; }

.heat { margin-top: auto; display: flex; align-items: center; justify-content: space-between; gap: 4px;
  padding: 3px var(--s-2); min-height: 28px; color: var(--ink); }
.hp { font-family: var(--f-display); font-weight: 700; font-size: var(--t-sm); }
.h0 { background: var(--heat-0); }
.h1 { background: var(--heat-1); }
.h2 { background: var(--heat-2); }
.h3 { background: var(--heat-3); }
.h4 { background: var(--heat-4); color: #fff; }
.sold { display: inline-flex; align-items: center; gap: 2px; font-family: var(--f-display); font-weight: 700; font-size: var(--t-sm);
  padding: 0 4px; background: var(--sheet); color: var(--festivo); border-radius: var(--r-sm); }
.closed { margin-top: auto; padding: 3px var(--s-2) var(--s-2); font-size: var(--t-xs); color: var(--ink-3);
  font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; }

.tip { position: absolute; z-index: 5; bottom: calc(100% + 6px); left: 50%; transform: translate(-50%, 4px);
  width: 236px; display: grid; gap: 2px; padding: var(--s-3); background: var(--ink); color: #fff; border-radius: var(--r-sm);
  box-shadow: var(--shadow-lift); font-size: var(--t-sm); line-height: 1.35; text-align: left;
  opacity: 0; visibility: hidden; pointer-events: none; transition: opacity 140ms var(--ease-out), transform 140ms var(--ease-out), visibility 140ms; }
.tip--l { left: 0; transform: translate(0, 4px); }
.tip--r { left: auto; right: 0; transform: translate(0, 4px); }
.day:hover .tip, .day:focus .tip { opacity: 1; visibility: visible; transform: translate(-50%, 0); }
.day:hover .tip--l, .day:focus .tip--l, .day:hover .tip--r, .day:focus .tip--r { transform: translate(0, 0); }
.tip__date { font-family: var(--f-display); font-size: var(--t-md); text-transform: capitalize; }
.tip__ctx { color: #c9d0da; font-size: var(--t-xs); margin-bottom: 4px; }
.tip__row { display: flex; justify-content: space-between; gap: var(--s-3); border-top: 1px solid rgba(255, 255, 255, 0.14); padding-top: 2px; }
.tip__row .num { font-size: var(--t-md); }

@media (max-width: 560px) {
  .cal td, .day { height: 64px; min-height: 64px; }
  .dnum { font-size: 1.2rem; }
  .hp, .sold { font-size: var(--t-xs); }
  .heat { padding: 2px 4px; flex-wrap: wrap; }
}
</style>
