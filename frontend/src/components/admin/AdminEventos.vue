<script setup>
import { reactive, ref, computed } from "vue";
import { Plus, TrendingUp, TrendingDown } from "lucide-vue-next";
import { admin } from "./adminState.js";
import { HOY } from "../../data/demo.js";
import { fechaLarga, anio, signedPct } from "../../lib/format.js";

const eventos = computed(() => [...admin.eventos].sort((a, b) => a.fecha.localeCompare(b.fecha)));

const form = reactive({ fecha: "", nombre: "", sentido: "mas", pct: 10 });
const error = ref("");
function agregar() {
  error.value = "";
  if (!form.fecha) { error.value = "Elija la fecha del evento."; return; }
  if (!form.nombre.trim()) { error.value = "Escriba qué pasa ese día."; return; }
  const p = Number(form.pct);
  if (!(p > 0 && p <= 100)) { error.value = "El efecto debe estar entre 1 % y 100 %."; return; }
  if (admin.eventos.some((e) => e.fecha === form.fecha)) { error.value = "Ya hay un evento ese día. Por ahora se admite uno por fecha."; return; }
  admin.eventos.push({ fecha: form.fecha, nombre: form.nombre.trim(), efecto: (form.sentido === "mas" ? 1 : -1) * p / 100 });
  form.fecha = ""; form.nombre = ""; form.pct = 10;
}
</script>

<template>
  <div class="ev">
    <p class="intro">
      Lo que el modelo no puede saber solo: una feria, un paro, un partido. Indique cuánto cree que cambian las ventas ese día;
      el efecto se aplica a todos los platos.
    </p>

    <ul class="list" aria-label="Eventos registrados">
      <li v-for="e in eventos" :key="e.fecha + e.nombre" class="row" :class="{ past: e.fecha < HOY }">
        <span class="row__date">
          <strong class="cap">{{ fechaLarga(e.fecha) }}</strong>
          <span class="muted"> de {{ anio(e.fecha) }}{{ e.fecha < HOY ? " · ya pasó" : "" }}</span>
        </span>
        <span class="row__name">{{ e.nombre }}</span>
        <span class="eff" :class="e.efecto > 0 ? 'eff--up' : 'eff--down'">
          <component :is="e.efecto > 0 ? TrendingUp : TrendingDown" :size="18" aria-hidden="true" />
          <span class="num">{{ signedPct(e.efecto) }}</span>
          <span class="eff__t">{{ e.efecto > 0 ? "más ventas" : "menos ventas" }}</span>
        </span>
      </li>
    </ul>

    <form class="add" @submit.prevent="agregar" aria-labelledby="add-ev-t">
      <h3 id="add-ev-t" class="add__t">Agregar evento</h3>
      <div class="add__row">
        <label class="field">
          <span>Fecha</span>
          <input v-model="form.fecha" class="input" type="date" />
        </label>
        <label class="field grow">
          <span>Nombre</span>
          <input v-model="form.nombre" class="input" type="text" autocomplete="off" placeholder="Ej.: Partido de la Selección" />
        </label>
        <label class="field">
          <span>Efecto esperado</span>
          <select v-model="form.sentido" class="input">
            <option value="mas">Más ventas</option>
            <option value="menos">Menos ventas</option>
          </select>
        </label>
        <label class="field">
          <span>Cuánto (%)</span>
          <input v-model.number="form.pct" class="input pct" type="number" min="1" max="100" step="1" inputmode="numeric" />
        </label>
        <button class="btn btn--primary" type="submit"><Plus :size="18" aria-hidden="true" /> Agregar</button>
      </div>
      <p v-if="error" class="bad" role="alert">{{ error }}</p>
    </form>
  </div>
</template>

<style scoped>
.ev { display: grid; gap: var(--s-5); }
.intro { max-width: 70ch; color: var(--ink-2); }
.list { list-style: none; margin: 0; padding: 0; border-top: 2px solid var(--rule-strong); }
.row { display: grid; grid-template-columns: 260px minmax(0, 1fr) 220px; gap: var(--s-4); align-items: center; padding: var(--s-3) 0; border-bottom: 1px solid var(--rule); }
.row.past .row__name { color: var(--ink-3); }
.cap::first-letter { text-transform: uppercase; }
.eff { display: inline-flex; align-items: center; gap: var(--s-2); font-weight: 700; }
.eff .num { font-size: var(--t-xl); line-height: 1; }
.eff__t { font-size: var(--t-sm); }
.eff--up { color: var(--ok); }
.eff--down { color: var(--bad); }
.add { display: grid; gap: var(--s-3); padding-top: var(--s-4); border-top: 1px solid var(--rule); }
.add__t { font-size: var(--t-lg); text-transform: uppercase; letter-spacing: 0.04em; }
.add__row { display: flex; flex-wrap: wrap; gap: var(--s-3); align-items: end; }
.grow { flex: 1 1 220px; }
.pct { width: 100px; }
.bad { color: var(--bad); font-weight: 700; font-size: var(--t-sm); }
@media (max-width: 800px) { .row { grid-template-columns: 1fr; gap: var(--s-1); } }
</style>
