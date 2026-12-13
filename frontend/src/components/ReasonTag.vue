<script setup>
// Una razón de la predicción: el factor y cuánto mueve la demanda. El signo va escrito
// (no solo en color) para que se lea sin depender del color.
import { CalendarDays, GraduationCap, CloudRain, PartyPopper, Flag } from "lucide-vue-next";
import { signedPct } from "../lib/format.js";
defineProps({ razon: { type: Object, required: true } });
const icon = (tipo) => ({ dia: CalendarDays, clima: CloudRain, evento: PartyPopper, festivo: Flag }[tipo] || GraduationCap);
</script>

<template>
  <span class="tag" :class="razon.pct > 0 ? 'up' : 'down'">
    <component :is="icon(razon.tipo)" :size="14" :stroke-width="2.2" aria-hidden="true" />
    <span>{{ razon.texto }}</span>
    <strong class="num">{{ signedPct(razon.pct) }}</strong>
  </span>
</template>

<style scoped>
.tag { display: inline-flex; align-items: center; gap: 5px; padding: 2px 8px; border-radius: var(--r-sm);
  font-size: var(--t-sm); line-height: 1.6; border: 1px solid var(--rule); background: var(--sheet); color: var(--ink-2); white-space: nowrap; }
.tag strong { font-size: var(--t-md); }
.up strong { color: var(--ok); }
.down strong { color: var(--festivo); }
</style>
