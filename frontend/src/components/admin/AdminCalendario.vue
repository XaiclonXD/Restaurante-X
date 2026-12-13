<script setup>
import { reactive, ref, computed } from "vue";
import { Plus } from "lucide-vue-next";
import { admin } from "./adminState.js";
import { fechaLarga, numeroDia, nombreMes, anio, nombreDia } from "../../lib/format.js";
import { parse } from "../../data/demo.js";

const TIPOS = [
  { id: "clases", nombre: "Clases", efecto: "Demanda normal: es la referencia del modelo." },
  { id: "parciales", nombre: "Exámenes", efecto: "Un poco menos de estudiantes almorzando." },
  { id: "vacaciones", nombre: "Vacaciones", efecto: "Mucha menos gente de la U: la demanda baja bastante." },
];
const tipoDe = (id) => TIPOS.find((t) => t.id === id) || TIPOS[0];

/** "del 3 de agosto al 21 de noviembre de 2026" (con año en ambas si cambia). */
function rango(desde, hasta) {
  const a1 = anio(desde), a2 = anio(hasta);
  const ini = `${numeroDia(desde)} de ${nombreMes(desde)}${a1 !== a2 ? ` de ${a1}` : ""}`;
  return `del ${ini} al ${numeroDia(hasta)} de ${nombreMes(hasta)} de ${a2}`;
}
const dias = (desde, hasta) => Math.round((parse(hasta) - parse(desde)) / 86400000) + 1;

const periodos = computed(() => [...admin.periodos].sort((a, b) => a.desde.localeCompare(b.desde)));
const festivos = computed(() => [...admin.festivos].sort((a, b) => a.fecha.localeCompare(b.fecha)));

const form = reactive({ nombre: "", tipo: "clases", desde: "", hasta: "" });
const error = ref("");
function agregar() {
  error.value = "";
  if (!form.nombre.trim()) { error.value = "Escriba el nombre del periodo."; return; }
  if (!form.desde || !form.hasta) { error.value = "Indique las fechas de inicio y fin."; return; }
  if (form.hasta < form.desde) { error.value = "La fecha de fin es anterior a la de inicio."; return; }
  const choca = admin.periodos.find((p) => form.desde <= p.hasta && form.hasta >= p.desde);
  if (choca) { error.value = `Se cruza con «${choca.nombre}» (${rango(choca.desde, choca.hasta)}).`; return; }
  admin.periodos.push({ id: `p${Date.now()}`, nombre: form.nombre.trim(), tipo: form.tipo, desde: form.desde, hasta: form.hasta });
  form.nombre = ""; form.desde = ""; form.hasta = "";
}
</script>

<template>
  <div class="cal">
    <p class="intro">
      El calendario de la Universidad de Pamplona y los festivos cambian cuánta gente llega al restaurante.
      El modelo los usa para cada predicción: si un periodo está mal, el plan de esos días también lo estará.
    </p>

    <section aria-labelledby="per-t" class="block">
      <h3 id="per-t" class="sub">Periodos académicos</h3>
      <ul class="list">
        <li v-for="p in periodos" :key="p.id" class="row">
          <span class="chip" :class="'chip--' + p.tipo">{{ tipoDe(p.tipo).nombre }}</span>
          <span class="row__main">
            <strong>{{ p.nombre }}</strong>
            <span class="row__d">{{ rango(p.desde, p.hasta) }} · {{ dias(p.desde, p.hasta) }} días</span>
          </span>
          <span class="row__e muted">{{ tipoDe(p.tipo).efecto }}</span>
        </li>
      </ul>

      <form class="add" @submit.prevent="agregar" aria-labelledby="add-per-t">
        <h4 id="add-per-t" class="add__t">Agregar periodo</h4>
        <div class="add__row">
          <label class="field grow">
            <span>Nombre</span>
            <input v-model="form.nombre" class="input" type="text" autocomplete="off" placeholder="Ej.: Intersemestral" />
          </label>
          <label class="field">
            <span>Tipo</span>
            <select v-model="form.tipo" class="input">
              <option v-for="t in TIPOS" :key="t.id" :value="t.id">{{ t.nombre }}</option>
            </select>
          </label>
          <label class="field">
            <span>Desde</span>
            <input v-model="form.desde" class="input" type="date" />
          </label>
          <label class="field">
            <span>Hasta</span>
            <input v-model="form.hasta" class="input" type="date" :min="form.desde || undefined" />
          </label>
          <button class="btn btn--primary" type="submit"><Plus :size="18" aria-hidden="true" /> Agregar</button>
        </div>
        <p v-if="error" class="bad" role="alert">{{ error }}</p>
      </form>
    </section>

    <section aria-labelledby="fes-t" class="block">
      <h3 id="fes-t" class="sub">Festivos</h3>
      <p class="small">Días festivos de Colombia (ya trasladados al lunes cuando aplica). En festivo la demanda cae casi a la mitad.</p>
      <ul class="list">
        <li v-for="f in festivos" :key="f.fecha" class="row row--fest">
          <span class="date num" aria-hidden="true">{{ numeroDia(f.fecha) }}</span>
          <span class="row__main">
            <strong>{{ f.nombre }}</strong>
            <span class="row__d">{{ fechaLarga(f.fecha) }} de {{ anio(f.fecha) }}</span>
          </span>
          <span class="row__e fest">Festivo<span class="sr-only">, {{ nombreDia(f.fecha) }}</span></span>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.cal { display: grid; gap: var(--s-6); }
.intro { max-width: 70ch; color: var(--ink-2); }
.block { display: grid; gap: var(--s-3); }
.sub { font-size: var(--t-lg); text-transform: uppercase; letter-spacing: 0.04em; }
.small { font-size: var(--t-sm); color: var(--ink-2); }
.list { list-style: none; margin: 0; padding: 0; border-top: 2px solid var(--rule-strong); }
.row { display: grid; grid-template-columns: 130px minmax(0, 1fr) minmax(0, 1fr); gap: var(--s-4); align-items: center;
  padding: var(--s-3) 0; border-bottom: 1px solid var(--rule); }
.row__main { display: grid; }
.row__d { font-size: var(--t-sm); color: var(--ink-2); }
.row__e { font-size: var(--t-sm); }
.chip { justify-self: start; font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em;
  font-size: var(--t-sm); padding: 2px 10px; border-radius: var(--r-sm); border: 1.5px solid currentColor; }
.chip--clases { color: #236240; background: var(--p-clases-tint); }
.chip--parciales { color: #8a4800; background: var(--p-parciales-tint); }
.chip--vacaciones { color: #175b88; background: var(--p-vacaciones-tint); }
.date { font-size: var(--t-2xl); line-height: 1; color: var(--festivo); }
.fest { justify-self: start; color: var(--festivo); font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; }
.add { display: grid; gap: var(--s-3); padding-top: var(--s-3); }
.add__t { font-family: var(--f-display); font-weight: 700; font-size: 1.1rem; text-transform: uppercase; letter-spacing: 0.04em; }
.add__row { display: flex; flex-wrap: wrap; gap: var(--s-3); align-items: end; }
.grow { flex: 1 1 200px; }
.bad { color: var(--bad); font-weight: 700; font-size: var(--t-sm); }
@media (max-width: 800px) { .row { grid-template-columns: 110px 1fr; } .row__e { grid-column: 2; } }
</style>
