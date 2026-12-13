<script setup>
// Tira semanal del calendario de pared: cada día es una celda impresa con su número,
// festivo en rojo, franja del periodo académico arriba, clima y total previsto.
import { diaCorto, numeroDia, nombreMes } from "../lib/format.js";
import WeatherMark from "./WeatherMark.vue";

const props = defineProps({
  days: { type: Array, required: true },     // salida de semana()
  modelValue: { type: String, default: null }, // fecha seleccionada
  range: { type: Number, default: 0 },          // resalta N días desde modelValue (lista de compras)
  showTotal: { type: Boolean, default: true },
});
const emit = defineEmits(["update:modelValue"]);
const inRange = (i) => {
  if (!props.range) return false;
  const start = props.days.findIndex((d) => d.fecha === props.modelValue);
  return start >= 0 && i >= start && i < start + props.range;
};
</script>

<template>
  <ol class="week" role="list">
    <li v-for="(d, i) in days" :key="d.fecha">
      <button
        type="button"
        class="day"
        :class="{ 'is-selected': d.fecha === modelValue, 'is-red': d.festivo || d.dia === 6, 'in-range': inRange(i) }"
        :aria-pressed="d.fecha === modelValue"
        @click="emit('update:modelValue', d.fecha)"
      >
        <span class="strip" :class="d.periodo ? 'p-' + d.periodo.id : ''">
          {{ d.periodo ? d.periodo.nombre : "" }}
        </span>
        <span class="top">
          <span class="caps wd">{{ diaCorto(d.dia) }}</span>
          <span class="mes muted">{{ nombreMes(d.fecha).slice(0, 3) }}</span>
        </span>
        <span class="num big">{{ numeroDia(d.fecha) }}</span>
        <span class="note" v-if="d.festivo">{{ d.festivo }}</span>
        <span class="note ev" v-else-if="d.evento">{{ d.evento.nombre }}</span>
        <span class="note" v-else>&nbsp;</span>
        <span class="foot">
          <WeatherMark :clima="d.clima" compact />
          <span v-if="showTotal" class="total"><span class="num">{{ d.total }}</span> porc.</span>
        </span>
      </button>
    </li>
  </ol>
</template>

<style scoped>
.week { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); border: 2px solid var(--rule-strong); background: var(--sheet); }
.week li + li .day { border-left: 1px solid var(--rule); }
.day {
  position: relative; width: 100%; height: 100%; min-width: 0; overflow: hidden; display: grid; grid-template-rows: auto auto 1fr auto auto; gap: 2px;
  text-align: left; background: var(--sheet); border: 0; padding: 0 var(--s-3) var(--s-3); cursor: pointer;
  transition: background 160ms var(--ease-out);
}
.day:hover { background: var(--sheet-2); }
.strip { display: block; margin: 0 calc(-1 * var(--s-3)); padding: 3px var(--s-3); min-height: 22px;
  font-family: var(--f-display); font-weight: 700; font-size: var(--t-xs); text-transform: uppercase; letter-spacing: 0.06em;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: var(--ink-3); }
.p-clases { background: var(--p-clases-tint); color: var(--p-clases); }
.p-parciales { background: var(--p-parciales-tint); color: var(--p-parciales); }
.p-vacaciones { background: var(--p-vacaciones-tint); color: var(--p-vacaciones); }
.top { display: flex; justify-content: space-between; align-items: baseline; margin-top: var(--s-2); }
.wd { font-size: var(--t-sm); }
.mes { font-size: var(--t-xs); text-transform: uppercase; letter-spacing: 0.06em; }
.big { font-size: 3.4rem; line-height: 0.9; }
.is-red .big, .is-red .wd { color: var(--festivo); }
.note { font-size: var(--t-xs); color: var(--festivo); line-height: 1.25; min-height: 2.5em; }
.note.ev { color: var(--ink-2); }
.foot { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: var(--s-1) var(--s-2); font-size: var(--t-sm); color: var(--ink-2); }
.total .num { font-size: var(--t-lg); color: var(--ink); }
.is-selected { background: var(--sheet); box-shadow: inset 0 0 0 3px var(--ink); z-index: 1; }
.is-selected:hover { background: var(--sheet); }
.in-range:not(.is-selected) { background: var(--action-tint); }
@media (max-width: 900px) {
  .big { font-size: 2.4rem; }
  .note, .total { display: none; }
}
</style>
