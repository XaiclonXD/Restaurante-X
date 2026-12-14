<script setup>
// Plan del día: la hoja arrancable del calendario (el día y su contexto) junto a la
// hoja de preparación (porciones por plato, rango esperado, razones y ajuste manual).
import { computed, ref } from "vue";
import { RouterLink } from "vue-router";
import { Minus, Plus, ShoppingBasket, ClipboardCheck, Info } from "lucide-vue-next";
import { store, setAjuste } from "../store.js";
import { semana, HOY, PLATOS, periodoDe, climaDe, eventoDe, FESTIVOS, weekday } from "../data/demo.js";
import { planDelDia, fraseRazones } from "../lib/plan.js";
import { nombreDia, numeroDia, nombreMes, anio, fechaLarga } from "../lib/format.js";
import WeekStrip from "../components/WeekStrip.vue";
import WeatherMark from "../components/WeatherMark.vue";
import ReasonTag from "../components/ReasonTag.vue";
import ModeloIA from "../components/ModeloIA.vue";
import VentasRecientes from "../components/VentasRecientes.vue";

const dias = semana(HOY);
const plan = computed(() => planDelDia(store.fecha));
const ctx = computed(() => ({
  periodo: periodoDe(store.fecha),
  clima: climaDe(store.fecha),
  evento: eventoDe(store.fecha),
  festivo: FESTIVOS[store.fecha] || null,
  rojo: Boolean(FESTIVOS[store.fecha]) || weekday(store.fecha) === 6,
}));
const total = computed(() => plan.value.reduce((s, r) => s + r.final, 0));
const ajustados = computed(() => plan.value.filter((r) => r.ajuste).length);
const escala = computed(() => Math.max(...plan.value.map((r) => Math.max(r.pred.alto, r.final))) * 1.08);

// edición del motivo de un ajuste
const motivos = ref({});
function cambiar(row, paso) {
  const actual = row.ajuste?.delta || 0;
  const delta = Math.max(-row.pred.sugerido, actual + paso);
  setAjuste(store.fecha, row.plato.id, delta, row.ajuste?.motivo || motivos.value[row.plato.id] || "");
}
function guardarMotivo(row, texto) {
  motivos.value[row.plato.id] = texto;
  if (row.ajuste) setAjuste(store.fecha, row.plato.id, row.ajuste.delta, texto);
}
const pos = (x) => `${(x / escala.value) * 100}%`;
</script>

<template>
  <div class="plan">
    <!-- hoja arrancable del día -->
    <aside class="tear-wrap" aria-live="polite">
      <Transition name="tear" mode="out-in">
        <article :key="store.fecha" class="tear sheet">
          <div class="perforation" aria-hidden="true"></div>
          <p class="tear__wd caps" :class="{ red: ctx.rojo }">{{ nombreDia(store.fecha) }}</p>
          <p class="tear__num num" :class="{ red: ctx.rojo }">{{ numeroDia(store.fecha) }}</p>
          <p class="tear__month caps">{{ nombreMes(store.fecha) }} {{ anio(store.fecha) }}</p>

          <ul class="facts" role="list">
            <li v-if="ctx.festivo" class="fact fact--red"><strong>Festivo</strong> {{ ctx.festivo }}</li>
            <li v-if="ctx.periodo" class="fact">
              <span class="chip" :class="'p-' + ctx.periodo.id">{{ ctx.periodo.nombre }}</span>
              <span class="muted">Universidad de Pamplona</span>
            </li>
            <li class="fact"><WeatherMark :clima="ctx.clima" /></li>
            <li v-if="ctx.evento" class="fact"><strong>Evento</strong> {{ ctx.evento.nombre }}</li>
          </ul>

          <dl class="totals">
            <div><dt>Porciones a preparar</dt><dd class="num">{{ total }}</dd></div>
            <div><dt>Platos en el plan</dt><dd class="num">{{ plan.length }}</dd></div>
            <div><dt>Ajustes manuales</dt><dd class="num">{{ ajustados }}</dd></div>
          </dl>

          <div class="tear__actions">
            <RouterLink to="/compras" class="btn btn--small"><ShoppingBasket :size="16" aria-hidden="true" /> Lista de compras</RouterLink>
            <RouterLink to="/cierre" class="btn btn--small"><ClipboardCheck :size="16" aria-hidden="true" /> Cierre del día</RouterLink>
          </div>
        </article>
      </Transition>
    </aside>

    <section class="main">
      <header class="main__head">
        <h1>Plan del {{ fechaLarga(store.fecha) }}</h1>
        <p class="muted">Cuántas porciones preparar de cada plato.</p>
      </header>

      <ModeloIA />

      <VentasRecientes />

      <WeekStrip :days="dias" v-model="store.fecha" />

      <ul class="dishes" role="list">
        <li v-for="row in plan" :key="row.plato.id" class="dish sheet" :class="{ adjusted: row.ajuste }">
          <div class="dish__info">
            <h2 class="dish__name">{{ row.plato.nombre }}</h2>
            <p class="dish__why">{{ fraseRazones(row.pred.razones) }}</p>
            <details class="more">
              <summary>Ver rango y factores</summary>
              <div class="range" :aria-label="`Ventas esperadas entre ${row.pred.bajo} y ${row.pred.alto}; lo más probable ${row.pred.esperado}`" role="img">
                <span class="range__band" :style="{ left: pos(row.pred.bajo), width: `calc(${pos(row.pred.alto)} - ${pos(row.pred.bajo)})` }"></span>
                <span class="range__dot" :style="{ left: pos(row.pred.esperado) }"></span>
                <span class="range__cut" :style="{ left: pos(row.final) }"></span>
              </div>
              <p class="range__label">Se venderían entre <strong>{{ row.pred.bajo }}</strong> y <strong>{{ row.pred.alto }}</strong> (lo más probable: {{ row.pred.esperado }}). La marca negra es lo que se prepara.</p>
              <div class="tags">
                <ReasonTag v-for="r in row.pred.razones" :key="r.texto" :razon="r" />
              </div>
            </details>
          </div>

          <div class="dish__qty">
            <span class="portions num">{{ row.final }}</span>
            <span class="portions__lbl">porciones</span>
            <span v-if="row.ajuste" class="portions__note">modelo {{ row.pred.sugerido }}, ajuste {{ row.ajuste.delta > 0 ? "+" : "−" }}{{ Math.abs(row.ajuste.delta) }}</span>
          </div>

          <div class="dish__adjust">
            <span class="adjust__lbl">Ajustar</span>
            <div class="stepper" role="group" :aria-label="`Ajustar ${row.plato.nombre}`">
              <button type="button" class="step" @click="cambiar(row, -1)" :aria-label="`Una porción menos de ${row.plato.nombre}`"><Minus :size="18" /></button>
              <span class="step__val num" aria-live="polite">{{ row.ajuste ? (row.ajuste.delta > 0 ? "+" : "−") + Math.abs(row.ajuste.delta) : "0" }}</span>
              <button type="button" class="step" @click="cambiar(row, 1)" :aria-label="`Una porción más de ${row.plato.nombre}`"><Plus :size="18" /></button>
            </div>
            <input v-if="row.ajuste" class="input motivo" :value="row.ajuste.motivo" placeholder="¿Por qué? (reserva, evento…)"
              :aria-label="`Motivo del ajuste de ${row.plato.nombre}`" @change="guardarMotivo(row, $event.target.value)" />
          </div>
        </li>
      </ul>
      <p class="how muted"><Info :size="16" aria-hidden="true" /> Las porciones incluyen un pequeño margen de seguridad para no quedarse corto. Usted decide: ajuste con + y − si sabe algo que el modelo no sabe.</p>
    </section>
  </div>
</template>

<style scoped>
.plan { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: var(--s-6); align-items: start; }

/* hoja arrancable */
.tear-wrap { position: sticky; top: var(--s-5); perspective: 1200px; }
.tear { position: relative; padding: var(--s-6) var(--s-5) var(--s-5); overflow: hidden; }
.perforation { position: absolute; inset: 0 0 auto 0; height: 14px; background: var(--band);
  -webkit-mask: radial-gradient(circle 4px at 8px 14px, transparent 98%, #000) 0 0 / 16px 14px repeat-x;
          mask: radial-gradient(circle 4px at 8px 14px, transparent 98%, #000) 0 0 / 16px 14px repeat-x; }
.tear__wd { font-size: var(--t-xl); margin-top: var(--s-3); }
.tear__num { font-size: var(--t-hero); line-height: 0.85; letter-spacing: -0.02em; }
.tear__month { font-size: var(--t-lg); color: var(--ink-2); margin-top: var(--s-2); }
.red { color: var(--festivo); }
.facts { list-style: none; margin: var(--s-5) 0 0; padding: var(--s-4) 0 0; border-top: 2px solid var(--rule-strong); display: grid; gap: var(--s-3); }
.fact { display: flex; flex-wrap: wrap; align-items: center; gap: var(--s-2); font-size: var(--t-sm); }
.fact strong { font-family: var(--f-display); text-transform: uppercase; letter-spacing: 0.05em; }
.fact--red { color: var(--festivo); }
.chip { font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; font-size: var(--t-xs); padding: 3px 8px; border-radius: var(--r-sm); }
.p-clases { background: var(--p-clases-tint); color: var(--p-clases); }
.p-parciales { background: var(--p-parciales-tint); color: var(--p-parciales); }
.p-vacaciones { background: var(--p-vacaciones-tint); color: var(--p-vacaciones); }
.totals { margin: var(--s-5) 0 0; display: grid; gap: 0; border-top: 1px solid var(--rule); }
.totals div { display: flex; justify-content: space-between; align-items: baseline; padding: var(--s-2) 0; border-bottom: 1px solid var(--rule); }
.totals dt { font-size: var(--t-sm); color: var(--ink-2); }
.totals dd { margin: 0; font-size: var(--t-xl); }
.tear__actions { display: grid; gap: var(--s-2); margin-top: var(--s-5); }
.tear__actions .btn { justify-content: center; text-decoration: none; }

.tear-enter-active { transition: transform 420ms var(--ease-out), opacity 420ms var(--ease-out); transform-origin: top center; }
.tear-leave-active { transition: transform 220ms ease-in, opacity 220ms ease-in, clip-path 220ms ease-in; transform-origin: top left; }
.tear-enter-from { transform: translateY(10px); opacity: 0; }
.tear-leave-to { transform: rotate(-4deg) translateY(-24px); opacity: 0; clip-path: inset(0 0 40% 0); }

/* hoja de preparación */
.main { display: grid; gap: var(--s-5); min-width: 0; }
.main__head { display: grid; gap: var(--s-2); }
.main__head h1 { font-size: var(--t-2xl); }
.main__head h1::first-letter { text-transform: uppercase; }
.main__head p { max-width: 70ch; }
.dishes { list-style: none; margin: 0; padding: 0; display: grid; gap: var(--s-3); }
.dish { display: grid; grid-template-columns: minmax(0, 1fr) 130px 190px; gap: var(--s-5); align-items: center; padding: var(--s-4) var(--s-5); }
.dish.adjusted { box-shadow: inset 5px 0 0 var(--action), var(--shadow-sheet); }
.dish__info { display: grid; gap: var(--s-2); min-width: 0; }
.dish__name { font-size: var(--t-xl); }
.dish__why { font-size: var(--t-md); color: var(--ink-2); max-width: 60ch; line-height: 1.4; }
.dish__qty { text-align: center; display: grid; justify-items: center; }
.portions { font-size: 4rem; line-height: 0.95; }
.portions__lbl { font-size: var(--t-sm); color: var(--ink-3); }
.portions__note { font-size: var(--t-xs); color: var(--action); font-weight: 700; margin-top: 2px; }
.dish__adjust { display: grid; gap: var(--s-2); justify-items: start; }
.adjust__lbl { font-size: var(--t-xs); text-transform: uppercase; letter-spacing: 0.06em; color: var(--ink-3); font-weight: 700; }
.more { font-size: var(--t-sm); }
.more summary { cursor: pointer; color: var(--action); font-weight: 700; width: fit-content; padding: 2px 0; }
.more[open] { padding-top: var(--s-1); }
.range { position: relative; height: 22px; border-bottom: 1px solid var(--rule-strong); margin-top: var(--s-3); max-width: 420px; }
.range__band { position: absolute; top: 6px; height: 10px; background: #c9d0da; border-radius: 2px; }
.range__dot { position: absolute; top: 5px; width: 12px; height: 12px; margin-left: -6px; border-radius: 50%; background: var(--sheet); border: 3px solid var(--ink); }
.range__cut { position: absolute; top: -2px; height: 26px; width: 3px; margin-left: -1.5px; background: var(--ink); }
.range__label { margin-top: var(--s-2); color: var(--ink-2); }
.tags { display: flex; flex-wrap: wrap; gap: var(--s-1); margin-top: var(--s-3); }
.stepper { display: inline-flex; align-items: center; border: 1.5px solid var(--rule-strong); border-radius: var(--r-sm); }
.step { width: 44px; height: 44px; display: grid; place-items: center; border: 0; background: var(--sheet); cursor: pointer; }
.step:hover { background: var(--sheet-2); }
.step__val { min-width: 48px; text-align: center; font-size: var(--t-lg); border-left: 1px solid var(--rule); border-right: 1px solid var(--rule); line-height: 44px; }
.motivo { width: 100%; min-height: 36px; font-size: var(--t-sm); }
.how { display: flex; gap: var(--s-2); align-items: flex-start; margin-top: var(--s-4); font-size: var(--t-sm); max-width: 90ch; }
.how svg { flex: none; margin-top: 2px; }

@media (max-width: 1280px) {
  .plan { grid-template-columns: 1fr; }
  .tear-wrap { position: static; }
  .tear { display: grid; grid-template-columns: auto minmax(0, 1fr) minmax(0, 1fr); column-gap: var(--s-6); align-items: start; padding-bottom: var(--s-4); }
  .tear__wd, .tear__num, .tear__month { grid-column: 1; }
  .facts { grid-column: 2; grid-row: 1 / span 3; margin: var(--s-3) 0 0; border-top: 0; padding-top: 0; }
  .totals { grid-column: 3; grid-row: 1 / span 3; margin-top: var(--s-3); }
  .tear__actions { display: none; }
  .tear__num { font-size: 5rem; }
}
@media (max-width: 820px) {
  .dish { grid-template-columns: 1fr auto; }
  .dish__adjust { grid-column: 1 / -1; grid-auto-flow: column; justify-content: start; align-items: center; }
}
</style>
