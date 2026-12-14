<script setup>
// CU-04 Cierre del día: después del servicio, el jefe de cocina registra por plato lo que
// preparó, vendió y desechó, y si se agotó. Estos números alimentan la pantalla Indicadores.
import { computed, reactive, ref, watch } from "vue";
import { Save, Undo2, RotateCcw, CircleCheck, CircleAlert, Info } from "lucide-vue-next";
import WeekStrip from "../components/WeekStrip.vue";
import { store } from "../store.js";
import { guardarCierreDia } from "../data/api.js";
import { semana, addDays, HOY } from "../data/demo.js";
import { planDelDia } from "../lib/plan.js";
import { fechaLarga, n, pct } from "../lib/format.js";

const dias = semana(addDays(HOY, -6));
const fecha = computed(() => store.fecha);
const esFuturo = computed(() => fecha.value > HOY);
const plan = computed(() => planDelDia(fecha.value));

// ---------- borradores por día (solo en esta sesión; lo guardado vive en store.cierres) ----------
const borradores = reactive({});   // { fecha: { platoId: fila } }
const horaGuardado = reactive({}); // { fecha: "9:42 p. m." }

const txt = (v) => (v === null || v === undefined ? "" : String(v));
function base(f) {
  const guardado = store.cierres[f] || null;
  const out = {};
  for (const { plato, final } of planDelDia(f)) {
    const g = guardado?.[plato.id];
    out[plato.id] = g
      ? { preparadas: txt(g.preparadas), vendidas: txt(g.vendidas), desechadas: txt(g.desechadas),
          desManual: g.desechadas !== g.preparadas - g.vendidas, agotado: !!g.agotado }
      : { preparadas: txt(final), vendidas: "", desechadas: "", desManual: false, agotado: false };
  }
  return out;
}
// Crea el borrador del día la primera vez que se abre (fuera del computed, sin efectos secundarios).
watch(fecha, (f) => { if (!borradores[f]) borradores[f] = base(f); }, { immediate: true });
const filas = computed(() => borradores[fecha.value] || base(fecha.value));
const guardado = computed(() => store.cierres[fecha.value] || null);
const sucio = computed(() => JSON.stringify(filas.value) !== JSON.stringify(base(fecha.value)));

// ---------- lectura y validación ----------
function leer(v) {
  const s = txt(v).trim();
  if (s === "") return { vacio: true, valor: null };
  if (!/^-?\d+$/.test(s)) return { invalido: true, valor: null };
  return { valor: Number(s) };
}
const auto = (fila) => {
  const p = leer(fila.preparadas).valor, v = leer(fila.vendidas).valor;
  return p === null || v === null ? "" : String(Math.max(0, p - v));
};
function onEdit(fila, campo) {
  if (campo === "desechadas") fila.desManual = true;
  else if (!fila.desManual) fila.desechadas = auto(fila);
}
function recalcular(fila) {
  fila.desManual = false;
  fila.desechadas = auto(fila);
}

const NOMBRES = { preparadas: "Preparadas", vendidas: "Vendidas", desechadas: "Desechadas" };
function errores(fila) {
  const e = { campos: {}, mensajes: [] };
  const val = {};
  for (const c of ["preparadas", "vendidas", "desechadas"]) {
    const r = leer(fila[c]);
    // Si desechadas está vacía solo porque aún no hay vendidas, basta con pedir las vendidas.
    if (r.vacio && c === "desechadas" && !fila.desManual && e.campos.vendidas) continue;
    if (r.vacio) { e.campos[c] = true; e.mensajes.push(`Falta ${NOMBRES[c].toLowerCase()}.`); }
    else if (r.invalido) { e.campos[c] = true; e.mensajes.push(`${NOMBRES[c]}: escribe un número entero, sin puntos ni letras.`); }
    else if (r.valor < 0) { e.campos[c] = true; e.mensajes.push(`${NOMBRES[c]} no puede ser negativo.`); }
    else val[c] = r.valor;
  }
  const { preparadas: p, vendidas: v, desechadas: d } = val;
  if (p !== undefined && v !== undefined && v > p) {
    e.campos.vendidas = true;
    e.mensajes.push(`No se pueden vender más porciones (${n(v)}) de las que se prepararon (${n(p)}).`);
  } else if (p !== undefined && v !== undefined && d !== undefined && d > p - v) {
    e.campos.desechadas = true;
    e.mensajes.push(`Solo sobraron ${n(p - v)} porciones (preparadas − vendidas), así que no se pueden desechar ${n(d)}.`);
  }
  return e;
}
const filasVista = computed(() =>
  plan.value.map(({ plato, final }) => {
    const fila = filas.value[plato.id];
    return { plato, final, fila, err: errores(fila) };
  }),
);
const conError = computed(() => filasVista.value.filter((r) => r.err.mensajes.length));
const faltantes = computed(() => conError.value.filter((r) => r.err.mensajes.every((m) => m.startsWith("Falta"))));
const motivoBloqueo = computed(() => {
  if (esFuturo.value) return "Solo se puede cerrar un día que ya pasó.";
  if (!conError.value.length) return "";
  const k = conError.value.length;
  if (faltantes.value.length === k) return k === 1 ? `Falta completar 1 plato: ${conError.value[0].plato.nombre}.` : `Faltan datos en ${k} platos.`;
  return k === 1 ? `Revisa ${conError.value[0].plato.nombre}: hay un dato que no cuadra.` : `Revisa ${k} platos con datos que no cuadran.`;
});

// ---------- resumen del día (se calcula con lo que ya es válido) ----------
const resumen = computed(() => {
  let prep = 0, vend = 0, des = 0, agot = 0, absErr = 0, vendPlan = 0, completos = 0;
  for (const { final, fila, err } of filasVista.value) {
    if (fila.agotado) agot++;
    if (err.mensajes.length) continue;
    const p = Number(fila.preparadas), v = Number(fila.vendidas), d = Number(fila.desechadas);
    prep += p; vend += v; des += d; completos++;
    absErr += Math.abs(final - v); vendPlan += v;
  }
  return {
    prep, vend, des, agot, completos, total: filasVista.value.length,
    sobra: prep - vend - des,
    desperdicio: prep ? des / prep : null,
    wape: vendPlan ? absErr / vendPlan : null,
  };
});

// ---------- guardar / descartar ----------
const aviso = ref("");
const horaFmt = new Intl.DateTimeFormat("es-CO", { hour: "numeric", minute: "2-digit", hour12: true });
async function guardar() {
  if (motivoBloqueo.value) return;
  const out = {};
  for (const { plato, fila } of filasVista.value) {
    out[plato.id] = { preparadas: Number(fila.preparadas), vendidas: Number(fila.vendidas), desechadas: Number(fila.desechadas), agotado: fila.agotado };
  }
  store.cierres[fecha.value] = out;
  borradores[fecha.value] = base(fecha.value);
  horaGuardado[fecha.value] = horaFmt.format(new Date());
  const dia = fecha.value, hora = horaGuardado[dia];
  aviso.value = `Cierre del ${fechaLarga(dia)} guardado a las ${hora}.`;
  // También en la base de datos, para que Indicadores y el asistente lo vean desde cualquier equipo.
  try {
    await guardarCierreDia(dia, out);
  } catch (e) {
    aviso.value = `Cierre del ${fechaLarga(dia)} guardado solo en este equipo (${e.message}).`;
  }
}
function descartar() {
  borradores[fecha.value] = base(fecha.value);
  aviso.value = guardado.value ? "Cambios descartados: se volvió al cierre guardado." : "Cambios descartados: se volvió al plan del día.";
}
const estado = computed(() => {
  if (horaGuardado[fecha.value] && !sucio.value) return { tipo: "ok", texto: `Cierre guardado a las ${horaGuardado[fecha.value]}` };
  if (guardado.value) return { tipo: "edit", texto: sucio.value ? "Editando un cierre guardado · hay cambios sin guardar" : "Editando un cierre guardado" };
  return { tipo: "new", texto: sucio.value ? "Cierre nuevo · todavía sin guardar" : "Este día todavía no tiene cierre" };
});
const cerrado = (f) => !!store.cierres[f];
const ids = (id, c) => `c-${id}-${c}`;
// Un "falta" no se marca como error hasta que la persona toca esa fila.
const soloFaltas = (err) => err.mensajes.every((m) => m.startsWith("Falta"));
const visible = (fila, err) => err.mensajes.length > 0 && (fila.tocado || !soloFaltas(err));
</script>

<template>
  <div class="cierre">
    <WeekStrip :days="dias" v-model="store.fecha" />
    <ol class="marks" aria-label="Estado del cierre de cada día de la semana">
      <li v-for="d in dias" :key="d.fecha" :class="{ done: cerrado(d.fecha) }">
        <CircleCheck v-if="cerrado(d.fecha)" :size="14" :stroke-width="2.4" aria-hidden="true" />
        <span>{{ cerrado(d.fecha) ? "Cerrado" : "Sin cierre" }}</span>
        <span class="sr-only">{{ fechaLarga(d.fecha) }}</span>
      </li>
    </ol>

    <section class="sheet hoja" aria-labelledby="titulo-cierre">
      <header class="cab">
        <div>
          <h1 id="titulo-cierre">Cierre del {{ fechaLarga(fecha) }}</h1>
          <p class="sub">
            Después del servicio, anota por plato lo que pasó de verdad. Con estos números la pantalla
            <RouterLink to="/indicadores">Indicadores</RouterLink> mide el desperdicio, los platos agotados y qué tan bien se planeó.
          </p>
        </div>
        <p class="estado" :class="'is-' + estado.tipo">
          <CircleCheck v-if="estado.tipo === 'ok'" :size="18" :stroke-width="2.4" aria-hidden="true" />
          <Info v-else :size="18" :stroke-width="2.4" aria-hidden="true" />
          <span>{{ estado.texto }}</span>
        </p>
      </header>

      <div v-if="esFuturo" class="futuro">
        <p>El {{ fechaLarga(fecha) }} todavía no ha pasado, así que no tiene cierre. Elige un día de la semana de arriba.</p>
        <button type="button" class="btn btn--small" @click="store.fecha = HOY">Ir al cierre de hoy</button>
      </div>

      <div v-else class="cuerpo">
        <div class="tabla-wrap">
          <table class="table">
            <caption class="sr-only">Registro por plato del {{ fechaLarga(fecha) }}</caption>
            <thead>
              <tr>
                <th scope="col">Plato</th>
                <th scope="col" class="right">Planeado</th>
                <th scope="col">Preparadas</th>
                <th scope="col">Vendidas</th>
                <th scope="col">Desechadas</th>
                <th scope="col">Agotado</th>
              </tr>
            </thead>
            <tbody>
              <template v-for="{ plato, final, fila, err } in filasVista" :key="plato.id">
                <tr :class="{ 'has-err': visible(fila, err) }">
                  <th scope="row" class="plato">
                    {{ plato.nombre }}
                    <span class="cat muted">{{ plato.categoria }}</span>
                  </th>
                  <td class="right"><span class="num plan">{{ n(final) }}</span></td>
                  <td v-for="c in ['preparadas', 'vendidas', 'desechadas']" :key="c" class="cell">
                    <div class="inbox">
                      <input
                        :id="ids(plato.id, c)"
                        v-model="fila[c]"
                        class="input num-in"
                        type="text"
                        inputmode="numeric"
                        autocomplete="off"
                        :aria-label="`${c[0].toUpperCase() + c.slice(1)} de ${plato.nombre}`"
                        :aria-invalid="visible(fila, err) && err.campos[c] ? 'true' : 'false'"
                        :aria-describedby="visible(fila, err) ? ids(plato.id, 'err') : undefined"
                        :class="{ bad: visible(fila, err) && err.campos[c] }"
                        @input="fila.tocado = true; onEdit(fila, c)"
                      />
                      <button
                        v-if="c === 'desechadas' && fila.desManual"
                        type="button"
                        class="recalc"
                        :aria-label="`Calcular desechadas de ${plato.nombre} como preparadas menos vendidas`"
                        title="Volver a calcular: preparadas − vendidas"
                        @click="recalcular(fila)"
                      >
                        <RotateCcw :size="16" :stroke-width="2.2" aria-hidden="true" />
                      </button>
                    </div>
                    <span v-if="c === 'desechadas'" class="hint muted">{{ fila.desManual ? "Escrito a mano" : "Calculado" }}</span>
                  </td>
                  <td>
                    <label class="agot" :class="{ on: fila.agotado }">
                      <input v-model="fila.agotado" type="checkbox" />
                      <span>Se agotó</span>
                    </label>
                  </td>
                </tr>
                <tr v-if="visible(fila, err)" class="err-row">
                  <td colspan="6">
                    <p :id="ids(plato.id, 'err')" class="err" :class="{ soft: err.mensajes.every((m) => m.startsWith('Falta')) }">
                      <CircleAlert :size="16" :stroke-width="2.4" aria-hidden="true" />
                      <span>{{ plato.nombre }}: {{ err.mensajes.join(" ") }}</span>
                    </p>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>

          <dl class="ayuda">
            <div><dt>Planeado</dt><dd>Porciones del plan del día (sugerencia del modelo más tu ajuste).</dd></div>
            <div><dt>Preparadas</dt><dd>Lo que de verdad salió de la cocina. Empieza igual al plan; cámbialo si hiciste más o menos.</dd></div>
            <div><dt>Vendidas</dt><dd>Porciones cobradas, según la caja.</dd></div>
            <div><dt>Desechadas</dt><dd>Lo que se botó. Se calcula solo (preparadas − vendidas); escríbelo si guardaste algo para mañana o lo comió el personal.</dd></div>
            <div><dt>Se agotó</dt><dd>Márcalo si el plato se acabó antes de cerrar y hubo clientes que no lo pudieron pedir.</dd></div>
          </dl>
        </div>

        <aside class="totales" aria-labelledby="titulo-totales">
          <h2 id="titulo-totales">Totales del día</h2>
          <p class="muted cuenta">
            {{ resumen.completos === resumen.total ? `Los ${resumen.total} platos están completos.` : `Cuenta ${resumen.completos} de ${resumen.total} platos con datos completos.` }}
          </p>
          <dl class="libro">
            <div><dt>Porciones preparadas</dt><dd class="num">{{ n(resumen.prep) }}</dd></div>
            <div><dt>Porciones vendidas</dt><dd class="num">{{ n(resumen.vend) }}</dd></div>
            <div><dt>Porciones desechadas</dt><dd class="num">{{ n(resumen.des) }}</dd></div>
            <div v-if="resumen.sobra > 0" class="nota"><dt>Sobraron sin botar</dt><dd class="num">{{ n(resumen.sobra) }}</dd></div>
            <div class="sep">
              <dt>Desperdicio<small>de cada 100 porciones preparadas, cuántas se botaron</small></dt>
              <dd class="num">{{ resumen.desperdicio === null ? "—" : pct(resumen.desperdicio) }}</dd>
            </div>
            <div>
              <dt>Platos agotados<small>se acabaron antes de cerrar</small></dt>
              <dd class="num">{{ resumen.agot }} <span class="de">de {{ resumen.total }}</span></dd>
            </div>
            <div>
              <dt>Error de planeación<small>cuánto se alejó el plan de lo vendido (WAPE: suma de |planeado − vendidas| ÷ vendidas)</small></dt>
              <dd class="num">{{ resumen.wape === null ? "—" : pct(resumen.wape) }}</dd>
            </div>
          </dl>
          <p class="muted pie">Menos es mejor en desperdicio y en error. Se guardan con el cierre y aparecen en Indicadores.</p>
        </aside>
      </div>

      <footer v-if="!esFuturo" class="acciones">
        <p class="motivo" :class="{ bloq: motivoBloqueo }" id="motivo-guardar">
          <template v-if="motivoBloqueo">
            <CircleAlert :size="16" :stroke-width="2.4" aria-hidden="true" />
            <span>No se puede guardar todavía. {{ motivoBloqueo }}</span>
          </template>
          <span v-else>Todo cuadra. Guarda el cierre para que cuente en Indicadores.</span>
        </p>
        <div class="botones">
          <button type="button" class="btn" :disabled="!sucio" @click="descartar">
            <Undo2 :size="18" :stroke-width="2.2" aria-hidden="true" />
            Descartar cambios
          </button>
          <button type="button" class="btn btn--primary" :disabled="!!motivoBloqueo" aria-describedby="motivo-guardar" @click="guardar">
            <Save :size="18" :stroke-width="2.2" aria-hidden="true" />
            Guardar cierre
          </button>
        </div>
      </footer>
      <p class="sr-only" role="status" aria-live="polite">{{ aviso }}</p>
    </section>
  </div>
</template>

<style scoped>
.cierre { display: grid; gap: 0; }
.marks { list-style: none; margin: 0 0 var(--s-5); padding: 0; display: grid; grid-template-columns: repeat(7, minmax(0, 1fr));
  border: 2px solid var(--rule-strong); border-top: 0; background: var(--sheet-2); }
.marks li { display: flex; align-items: center; gap: 4px; padding: 4px var(--s-3); font-size: var(--t-xs); color: var(--ink-3); }
.marks li + li { border-left: 1px solid var(--rule); }
.marks li.done { color: var(--ok); font-weight: 700; background: var(--ok-tint); }

.hoja { padding: var(--s-6); }
.cab { display: flex; justify-content: space-between; align-items: flex-start; gap: var(--s-5); padding-bottom: var(--s-4); border-bottom: 2px solid var(--rule-strong); }
.cab h1 { font-size: var(--t-2xl); }
.cab h1::first-letter { text-transform: uppercase; }
.sub { margin-top: var(--s-2); color: var(--ink-2); max-width: 62ch; }
.estado { display: inline-flex; align-items: center; gap: var(--s-2); padding: var(--s-2) var(--s-3); border: 1.5px solid var(--rule);
  border-radius: var(--r-sm); font-weight: 700; font-size: var(--t-sm); white-space: nowrap; color: var(--ink-2); }
.estado.is-ok { border-color: var(--ok); background: var(--ok-tint); color: var(--ok); }
.estado.is-edit { border-color: var(--warn); background: var(--warn-tint); color: var(--warn); }

.futuro { padding: var(--s-6) 0; display: grid; gap: var(--s-3); justify-items: start; color: var(--ink-2); }

.cuerpo { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: var(--s-6); padding-top: var(--s-5); align-items: start; }
.tabla-wrap { min-width: 0; overflow-x: auto; }
.table th[scope="row"] { text-align: left; font-weight: 700; padding: var(--s-3); border-bottom: 1px solid var(--rule); }
.plato { min-width: 150px; }
.cat { display: block; font-weight: 400; font-size: var(--t-xs); }
.plan { font-size: var(--t-xl); }
.table td.cell { padding: var(--s-2); vertical-align: top; }
.table tr.has-err td, .table tr.has-err th { border-bottom-color: transparent; }
.inbox { display: flex; align-items: center; gap: 4px; }
.num-in { width: 84px; min-height: 44px; text-align: right; font-family: var(--f-display); font-weight: 700; font-size: var(--t-lg); }
.num-in.bad { border-color: var(--bad); background: var(--bad-tint); }
.recalc { min-width: 36px; min-height: 44px; display: inline-grid; place-items: center; border: 1.5px solid var(--rule); border-radius: var(--r-sm);
  background: var(--sheet); color: var(--ink-2); cursor: pointer; }
.recalc:hover { background: var(--sheet-2); color: var(--ink); }
.hint { display: block; font-size: var(--t-xs); margin-top: 2px; }
.agot { display: inline-flex; align-items: center; gap: var(--s-2); min-height: 44px; padding: 0 var(--s-3); border: 1.5px solid var(--rule);
  border-radius: var(--r-sm); cursor: pointer; white-space: nowrap; font-weight: 700; color: var(--ink-2); }
.agot input { width: 20px; height: 20px; margin: 0; accent-color: var(--festivo); }
.agot.on { border-color: var(--festivo); background: var(--festivo-tint); color: var(--festivo); }
.agot:has(input:focus-visible) { outline: 3px solid var(--action); outline-offset: 2px; }
.err-row td { padding: 0 var(--s-3) var(--s-3); }
.table tr.err-row:hover td { background: transparent; }
.err { display: flex; align-items: flex-start; gap: var(--s-2); font-size: var(--t-sm); color: var(--bad); font-weight: 600; }
.err svg { flex: none; margin-top: 3px; }
.err.soft { color: var(--ink-3); font-weight: 400; }

.ayuda { margin: var(--s-5) 0 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: var(--s-2) var(--s-5);
  font-size: var(--t-sm); color: var(--ink-2); }
.ayuda dt { font-family: var(--f-display); font-weight: 700; color: var(--ink); font-size: var(--t-md); }
.ayuda dd { margin: 0; }

.totales { border: 2px solid var(--rule-strong); padding: var(--s-4) var(--s-4) var(--s-3); position: sticky; top: var(--s-4); }
.totales h2 { font-size: var(--t-xl); padding-bottom: var(--s-2); border-bottom: 1px solid var(--rule-strong); }
.cuenta { font-size: var(--t-xs); margin-top: var(--s-2); }
.libro { margin: var(--s-2) 0 0; }
.libro > div { display: flex; justify-content: space-between; align-items: baseline; gap: var(--s-3); padding: var(--s-2) 0; border-bottom: 1px dotted var(--rule); }
.libro > div.sep { border-top: 2px solid var(--rule-strong); margin-top: var(--s-1); }
.libro dt { font-weight: 700; color: var(--ink); }
.libro dt small { display: block; font-weight: 400; font-size: var(--t-xs); color: var(--ink-3); line-height: 1.35; }
.libro dd { margin: 0; font-size: var(--t-xl); white-space: nowrap; }
.libro .nota dt { font-weight: 400; color: var(--ink-2); font-size: var(--t-sm); }
.libro .nota dd { font-size: var(--t-lg); color: var(--ink-2); }
.de { font-family: var(--f-body); font-weight: 400; font-size: var(--t-sm); color: var(--ink-3); }
.pie { font-size: var(--t-xs); margin-top: var(--s-3); }

.acciones { display: flex; justify-content: space-between; align-items: center; gap: var(--s-4); flex-wrap: wrap;
  margin-top: var(--s-5); padding-top: var(--s-4); border-top: 2px solid var(--rule-strong); }
.motivo { display: flex; align-items: center; gap: var(--s-2); color: var(--ink-2); font-size: var(--t-sm); }
.motivo.bloq { color: var(--bad); font-weight: 600; }
.botones { display: flex; gap: var(--s-3); flex-wrap: wrap; }
.botones .btn { min-height: 44px; }

@media (max-width: 1100px) {
  .cuerpo { grid-template-columns: 1fr; }
  .totales { position: static; order: -1; }
  .libro { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: var(--s-5); }
  .libro > div.sep { border-top: 1px dotted var(--rule); margin-top: 0; }
}
@media (max-width: 900px) {
  .hoja { padding: var(--s-4); }
  .cab { flex-direction: column; }
  .estado { white-space: normal; }
  .marks li { padding: 4px var(--s-2); }
  .num-in { width: 68px; }
}
@media (max-width: 640px) {
  .libro { grid-template-columns: 1fr; }
}
</style>
