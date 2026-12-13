<script setup>
// Panel que dice qué hace la IA en el plan: qué modelo, con cuántos datos y qué tan bien acierta.
import { computed } from "vue";
import { Sparkles, WifiOff } from "lucide-vue-next";
import { MODELO } from "../data/demo.js";
import { pct } from "../lib/format.js";

const i = computed(() => MODELO.info);
const mejora = computed(() => (i.value ? Math.round((1 - i.value.wape_modelo / i.value.wape_ingenuo) * 100) : 0));
</script>

<template>
  <aside v-if="MODELO.estado === 'conectado' && i" class="ia" aria-label="Sobre el modelo de inteligencia artificial">
    <Sparkles :size="22" aria-hidden="true" class="ia__icon" />
    <div class="ia__text">
      <p class="ia__title">Estas cifras las calcula una inteligencia artificial</p>
      <p>
        <strong>{{ i.algoritmo }}</strong> entrenado con {{ i.entrenado_con_dias }} días de ventas.
        En una prueba con los últimos 60 días se equivocó {{ pct(i.wape_modelo, 0) }} en promedio;
        repetir lo vendido la semana pasada se equivoca {{ pct(i.wape_ingenuo, 0) }}.
        Acierta un {{ mejora }} % más.
      </p>
      <p v-if="i.datos !== 'pos'" class="ia__warn">Las ventas usadas son inventadas para desarrollo: este porcentaje todavía no mide al restaurante real.</p>
    </div>
  </aside>
  <aside v-else-if="MODELO.estado === 'sin-conexion'" class="ia ia--off" role="status">
    <WifiOff :size="22" aria-hidden="true" class="ia__icon" />
    <div class="ia__text">
      <p class="ia__title">Sin conexión con el modelo</p>
      <p>Se muestran cifras de demostración. Inicie el servidor del modelo (backend) y recargue la página.</p>
    </div>
  </aside>
</template>

<style scoped>
.ia { display: flex; gap: var(--s-4); padding: var(--s-4) var(--s-5); background: var(--action-tint); border-left: 5px solid var(--action); border-radius: var(--r-sm); }
.ia--off { background: var(--warn-tint); border-left-color: var(--warn); }
.ia__icon { flex: none; margin-top: 2px; color: var(--action); }
.ia--off .ia__icon { color: var(--warn); }
.ia__text { display: grid; gap: var(--s-1); font-size: var(--t-md); line-height: 1.45; max-width: 80ch; }
.ia__title { font-family: var(--f-display); font-weight: 700; font-size: var(--t-lg); text-transform: uppercase; letter-spacing: 0.03em; }
.ia__warn { font-size: var(--t-sm); color: var(--ink-2); }
</style>
