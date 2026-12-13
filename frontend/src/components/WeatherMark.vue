<script setup>
import { CloudRain, CloudDrizzle, Cloud, Sun } from "lucide-vue-next";
import { n1 } from "../lib/format.js";
const props = defineProps({ clima: { type: Object, required: true }, compact: Boolean });
const icons = { lluvia: CloudRain, llovizna: CloudDrizzle, nublado: Cloud, sol: Sun };
const etiqueta = { lluvia: "Lluvia", llovizna: "Llovizna", nublado: "Nublado", sol: "Soleado" };
</script>

<template>
  <span class="wx" :title="`${etiqueta[clima.tipo]}: ${clima.lluvia} mm, ${n1(clima.temp)} °C`">
    <component :is="icons[clima.tipo]" :size="compact ? 16 : 20" :stroke-width="2" aria-hidden="true" />
    <span v-if="!compact">{{ etiqueta[clima.tipo] }} · </span>
    <span>{{ clima.lluvia > 0 ? clima.lluvia + " mm" : n1(clima.temp) + " °C" }}</span>
    <span class="sr-only" v-if="compact">{{ etiqueta[clima.tipo] }}</span>
  </span>
</template>

<style scoped>
.wx { display: inline-flex; align-items: center; gap: 4px; color: var(--ink-2); white-space: nowrap; }
</style>
