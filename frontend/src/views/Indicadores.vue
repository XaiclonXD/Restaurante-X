<script setup>
// Indicadores: octubre (línea base, planeado por intuición) frente a noviembre (piloto con
// el sistema). Dos hojas de mes con el desperdicio diario como mapa de calor, la tabla
// "antes y después" y la comparación de modelos de predicción. Todo es dato de demostración.
import { computed } from "vue";
import { Ban, Info } from "lucide-vue-next";
import { historia, INICIO_PILOTO, MODELOS, VERSION_MODELO, PLATOS, prediccion, HOY } from "../data/demo.js";
import { store } from "../store.js";
import { pct, n1, fechaLarga } from "../lib/format.js";
import MesCalendario from "../components/indicadores/MesCalendario.vue";
import PrecisionReal from "../components/indicadores/PrecisionReal.vue";
import { PASOS } from "../components/indicadores/heat.js";

const DESDE = "2026-10-01";

// Un cierre guardado en la demo (por plato) se convierte en el registro del día y reemplaza al de la historia.
function registroDeCierre(fecha, cierre) {
  let preparadas = 0, desechadas = 0, vendidas = 0, agotados = 0, errAbs = 0, conPred = 0;
  for (const [platoId, c] of Object.entries(cierre || {})) {
    if (!c || typeof c !== "object") continue;
    const prep = Number(c.preparadas) || 0, des = Number(c.desechadas) || 0;
    const ven = c.vendidas != null ? Number(c.vendidas) || 0 : Math.max(0, prep - des);
    preparadas += prep; desechadas += des; vendidas += ven;
    if (c.agotado) agotados += 1;
    const plato = PLATOS.find((p) => p.id === platoId);
    if (plato) { errAbs += Math.abs(prediccion(plato, fecha).esperado - ven); conPred += ven; }
  }
  if (!preparadas) return null;
  return { fecha, cerrado: false, piloto: fecha >= INICIO_PILOTO, preparadas, desechadas, vendidas, agotados,
    wape: conPred ? errAbs / conPred : null, propio: true };
}

const registros = computed(() => {
  const map = Object.fromEntries(historia().map((r) => [r.fecha, r]));
  for (const [fecha, cierre] of Object.entries(store.cierres || {})) {
    if (fecha < DESDE || fecha > HOY) continue;
    const r = registroDeCierre(fecha, cierre);
    if (r) map[fecha] = r;
  }
  return map;
});

const nCierresPropios = computed(() => Object.values(registros.value).filter((r) => r.propio).length);

function resumen(lista) {
  const abiertos = lista.filter((r) => !r.cerrado);
  const prep = abiertos.reduce((s, r) => s + r.preparadas, 0);
  const des = abiertos.reduce((s, r) => s + r.desechadas, 0);
  const conWape = abiertos.filter((r) => r.wape != null);
  return {
    dias: abiertos.length,
    desperdicio: prep ? des / prep : 0,
    agotados: abiertos.length ? abiertos.reduce((s, r) => s + r.agotados, 0) / abiertos.length : 0,
    wape: conWape.length ? conWape.reduce((s, r) => s + r.wape, 0) / conWape.length : 0,
  };
}

const todos = computed(() => Object.values(registros.value));
const base = computed(() => resumen(todos.value.filter((r) => !r.cerrado && !r.piloto)));
const piloto = computed(() => resumen(todos.value.filter((r) => !r.cerrado && r.piloto)));
const mesResumen = (prefijo) => resumen(todos.value.filter((r) => r.fecha.startsWith(prefijo)));
const octubre = computed(() => mesResumen("2026-10"));
const noviembre = computed(() => mesResumen("2026-11"));

const diferencia = (a, b, unidad, cola = "") => {
  const d = b - a;
  if (Math.abs(d) < 0.05) return "Sin cambio";
  return `${n1(Math.abs(d))} ${unidad} ${d < 0 ? "menos" : "más"}${cola}`;
};

const filas = computed(() => {
  const b = base.value, p = piloto.value;
  return [
    { id: "desp", nombre: "Porciones desechadas", detalle: "Desechadas ÷ preparadas",
      antes: b.desperdicio, despues: p.desperdicio, fmt: (x) => pct(x),
      dif: diferencia(b.desperdicio * 100, p.desperdicio * 100, "puntos") },
    { id: "agot", nombre: "Platos agotados por día", detalle: "Promedio de los días abiertos",
      antes: b.agotados, despues: p.agotados, fmt: (x) => n1(x),
      dif: diferencia(b.agotados, p.agotados, "platos", " por día") },
    { id: "wape", nombre: "Error de planeación (WAPE)", detalle: "Promedio diario",
      antes: b.wape, despues: p.wape, fmt: (x) => pct(x),
      dif: diferencia(b.wape * 100, p.wape * 100, "puntos") },
  ].map((f) => {
    const max = Math.max(f.antes, f.despues) || 1;
    return { ...f, wAntes: (f.antes / max) * 100, wDespues: (f.despues / max) * 100, mejora: f.despues < f.antes };
  });
});

const modelos = computed(() => [...MODELOS].sort((a, b) => a.wape - b.wape));
const maxWape = Math.max(...MODELOS.map((m) => m.wape));
</script>

<template>
  <div class="ind">
    <header class="head">
      <h1>Indicadores</h1>
      <p class="lede">Octubre, planeado por intuición (línea base), frente a noviembre con el sistema.</p>
    </header>

    <!-- 0. Datos reales de la base: acierto del modelo en días que ya pasaron -->
    <PrecisionReal />

    <!-- 1. Las dos hojas de mes -->
    <section class="sheet block" aria-labelledby="t-cal">
      <div class="block__head">
        <h2 id="t-cal">Desperdicio día por día</h2>
        <span class="demo">Datos de demostración</span>
      </div>
      <p class="block__sub">
        Cada día muestra qué parte de lo preparado se botó. El piloto con el sistema empezó el
        {{ fechaLarga(INICIO_PILOTO) }}.
      </p>

      <div class="months">
        <MesCalendario :anio="2026" :mes="10" nombre="Octubre" :registros="registros"
          :nota="`Línea base · ${octubre.dias} días abiertos · ${pct(octubre.desperdicio)} desechado`" />
        <MesCalendario :anio="2026" :mes="11" nombre="Noviembre" :registros="registros"
          :nota="`Con el sistema desde el ${fechaLarga(INICIO_PILOTO).split(' ').slice(1).join(' ')} · ${noviembre.dias} días abiertos · ${pct(noviembre.desperdicio)} desechado`" />
      </div>

      <div class="legend" aria-label="Convenciones">
        <div class="legend__group">
          <span class="legend__title">% desechado</span>
          <ol class="scale">
            <li v-for="(p, i) in PASOS" :key="i"><span class="sw" :class="'h' + i" aria-hidden="true"></span>{{ p.etiqueta }}</li>
          </ol>
        </div>
        <ul class="legend__group marks">
          <li><span class="sold" aria-hidden="true"><Ban :size="12" :stroke-width="2.6" />2</span> Platos que se agotaron</li>
          <li><span class="pilot" aria-hidden="true"></span> Día con el sistema</li>
          <li><span class="closedmark">Cerrado</span> No abrió</li>
          <li><span class="red num">7</span> Domingo o festivo</li>
          <li><span class="bar p-clases" aria-hidden="true"></span>Clases <span class="bar p-parciales" aria-hidden="true"></span>Exámenes finales</li>
        </ul>
      </div>
    </section>

    <div class="pair">
      <!-- 2. Antes y después -->
      <section class="sheet block" aria-labelledby="t-cmp">
        <div class="block__head">
          <h2 id="t-cmp">Antes y después</h2>
          <span class="demo">Datos de demostración</span>
        </div>
        <p class="block__sub">
          Línea base: {{ base.dias }} días abiertos sin el sistema. Piloto: {{ piloto.dias }} días abiertos con el sistema.
          En los tres indicadores, menos es mejor.
        </p>

        <table class="table cmp">
          <thead>
            <tr>
              <th scope="col">Indicador</th>
              <th scope="col">Línea base y piloto</th>
              <th scope="col" class="right">Diferencia</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="f in filas" :key="f.id">
              <th scope="row" class="cmp__name">
                {{ f.nombre }}
                <span class="muted cmp__det">{{ f.detalle }}</span>
              </th>
              <td>
                <div class="bars">
                  <span class="bars__lab">Línea base</span>
                  <span class="bars__track"><span class="bars__bar is-base" :style="{ width: f.wAntes + '%' }"></span></span>
                  <span class="num bars__val">{{ f.fmt(f.antes) }}</span>
                  <span class="bars__lab">Piloto</span>
                  <span class="bars__track"><span class="bars__bar is-pilot" :style="{ width: f.wDespues + '%' }"></span></span>
                  <span class="num bars__val">{{ f.fmt(f.despues) }}</span>
                </div>
              </td>
              <td class="right dif" :class="{ good: f.mejora }">{{ f.dif }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <!-- 3. Modelo de predicción -->
      <section class="sheet block" aria-labelledby="t-mod">
        <div class="block__head">
          <h2 id="t-mod">Modelo de predicción</h2>
          <span class="demo">Datos de demostración</span>
        </div>
        <p class="block__sub">WAPE: error total como porcentaje de lo vendido; menor es mejor.</p>

        <table class="table models">
          <thead>
            <tr>
              <th scope="col">Modelo</th>
              <th scope="col">WAPE</th>
              <th scope="col" class="right">MAE</th>
              <th scope="col" class="right">RMSE</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in modelos" :key="m.id" :class="{ active: m.activo }">
              <th scope="row" class="m__name">
                {{ m.nombre }}
                <span class="muted m__type">{{ m.tipo }}</span>
                <span v-if="m.activo" class="inuse">En uso</span>
              </th>
              <td>
                <span class="wbar">
                  <span class="wbar__track"><span class="wbar__bar" :style="{ width: (m.wape / maxWape) * 100 + '%' }"></span></span>
                  <span class="num wbar__val">{{ pct(m.wape) }}</span>
                </span>
              </td>
              <td class="right num">{{ n1(m.mae) }}</td>
              <td class="right num">{{ n1(m.rmse) }}</td>
            </tr>
          </tbody>
        </table>
        <p class="foot muted">MAE y RMSE en porciones por plato y día.</p>
        <p class="version">
          Versión <strong>{{ VERSION_MODELO.version }}</strong> · {{ VERSION_MODELO.algoritmo }}, entrenado el
          {{ fechaLarga(VERSION_MODELO.entrenado) }}. Próximo reentrenamiento: {{ fechaLarga(VERSION_MODELO.proximo) }}.
        </p>
      </section>
    </div>

    <p class="honest">
      <Info :size="18" :stroke-width="2.2" aria-hidden="true" />
      <span>
        Estas cifras son de demostración: no vienen de un restaurante real. Las cifras reales saldrán de los
        registros del cierre del día (porciones preparadas, desechadas y platos agotados).
        <template v-if="nCierresPropios"> {{ nCierresPropios === 1 ? "El día que cerraste" : `Los ${nCierresPropios} días que cerraste` }} en esta demo ya {{ nCierresPropios === 1 ? "aparece" : "aparecen" }} en el calendario.</template>
      </span>
    </p>
  </div>
</template>

<style scoped>
.ind { display: grid; gap: var(--s-5); }
.head { display: grid; gap: var(--s-2); }
.head h1 { font-size: var(--t-2xl); line-height: 1; }
.lede { font-size: var(--t-lg); color: var(--ink-2); max-width: 60ch; }

.block { padding: var(--s-5) var(--s-6) var(--s-6); min-width: 0; }
.block__head { display: flex; align-items: center; gap: var(--s-4); flex-wrap: wrap; }
.block__head h2 { font-size: var(--t-xl); }
.block__sub { margin-top: var(--s-2); color: var(--ink-2); max-width: 72ch; }
.demo { font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; font-size: var(--t-xs);
  padding: 2px 8px; border: 1.5px solid var(--festivo); color: var(--festivo); border-radius: var(--r-sm); white-space: nowrap; }

.months { margin-top: var(--s-5); display: grid; grid-template-columns: 1fr 1fr; gap: var(--s-7); }

/* convenciones */
.legend { margin-top: var(--s-5); padding-top: var(--s-4); border-top: 1px solid var(--rule);
  display: flex; flex-wrap: wrap; gap: var(--s-4) var(--s-7); font-size: var(--t-sm); color: var(--ink-2); }
.legend__group { display: flex; flex-wrap: wrap; align-items: center; gap: var(--s-2) var(--s-4); list-style: none; margin: 0; padding: 0; }
.legend__title { font-weight: 700; color: var(--ink); }
.scale { display: flex; flex-wrap: wrap; gap: var(--s-1) var(--s-3); list-style: none; margin: 0; padding: 0; }
.scale li, .marks li { display: inline-flex; align-items: center; gap: 6px; }
.sw { width: 22px; height: 14px; border: 1px solid rgba(20, 23, 28, 0.25); }
.h0 { background: var(--heat-0); } .h1 { background: var(--heat-1); } .h2 { background: var(--heat-2); }
.h3 { background: var(--heat-3); } .h4 { background: var(--heat-4); }
.sold { display: inline-flex; align-items: center; gap: 2px; font-family: var(--f-display); font-weight: 700;
  padding: 0 4px; color: var(--festivo); border: 1px solid var(--rule); border-radius: var(--r-sm); }
.pilot { width: 0; height: 0; border-style: solid; border-width: 0 12px 12px 0; border-color: transparent var(--ink) transparent transparent; }
.closedmark { font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; font-size: var(--t-xs); color: var(--ink-3); }
.red { color: var(--festivo); font-size: var(--t-lg); line-height: 1; }
.bar { display: inline-block; width: 22px; height: 4px; }
.bar + * { margin-left: 0; }
.p-clases { background: var(--p-clases); }
.p-parciales { background: var(--p-parciales); margin-left: var(--s-2); }

.pair { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: var(--s-5); align-items: start; }

/* antes y después */
.cmp { margin-top: var(--s-4); }
.cmp th[scope="row"] { font-family: var(--f-body); font-weight: 700; text-transform: none; letter-spacing: 0; font-size: var(--t-md);
  color: var(--ink); border-bottom: 1px solid var(--rule); padding: var(--s-3); vertical-align: middle; width: 30%; }
.cmp__det, .m__type { display: block; font-weight: 400; font-size: var(--t-xs); }
.bars { display: grid; grid-template-columns: auto minmax(60px, 1fr) auto; align-items: center; gap: 4px var(--s-2); }
.bars__lab { font-size: var(--t-xs); color: var(--ink-2); }
.bars__track { height: 12px; }
.bars__bar { display: block; height: 100%; }
.is-base { background: #8a93a2; }
.is-pilot { background: var(--ink); }
.bars__val { font-size: var(--t-lg); text-align: right; min-width: 4.2em; }
.dif { font-family: var(--f-display); font-weight: 700; font-size: var(--t-lg); white-space: nowrap; }
.dif.good { color: var(--ok); }

/* modelos */
.models { margin-top: var(--s-4); }
.models th[scope="row"] { font-family: var(--f-body); font-weight: 400; text-transform: none; letter-spacing: 0; font-size: var(--t-md);
  color: var(--ink); border-bottom: 1px solid var(--rule); padding: var(--s-3); }
.models tr.active th[scope="row"] { font-weight: 700; }
.models td.num { font-size: var(--t-lg); }
.inuse { display: inline-block; margin-top: 2px; font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em;
  font-size: var(--t-xs); padding: 1px 6px; background: var(--ink); color: #fff; border-radius: var(--r-sm); }
.wbar { display: flex; align-items: center; gap: var(--s-2); min-width: 150px; }
.wbar__track { flex: 1; height: 12px; }
.wbar__bar { display: block; height: 100%; background: #8a93a2; }
.active .wbar__bar { background: var(--ink); }
.wbar__val { font-size: var(--t-lg); min-width: 3.8em; text-align: right; }
.foot { margin-top: var(--s-2); font-size: var(--t-xs); }
.version { margin-top: var(--s-4); padding-top: var(--s-3); border-top: 1px solid var(--rule); font-size: var(--t-sm); color: var(--ink-2); }
.version strong { color: var(--ink); }

.honest { display: flex; gap: var(--s-2); align-items: flex-start; color: var(--ink-2); font-size: var(--t-sm); max-width: 90ch; }
.honest svg { flex: none; margin-top: 2px; }

@media (max-width: 1300px) {
  .pair { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 1100px) {
  .months { grid-template-columns: minmax(0, 1fr); gap: var(--s-6); }
}
@media (max-width: 700px) {
  .head h1 { font-size: var(--t-2xl); }
  .block { padding: var(--s-4); }
  .cmp, .cmp tbody, .cmp tr, .cmp td, .cmp th[scope="row"] { display: block; width: 100%; }
  .cmp thead { display: none; }
  .cmp th[scope="row"] { border-bottom: 0; padding-bottom: 0; }
  .cmp td.dif { text-align: left; padding-top: 0; }
  .models { font-size: var(--t-sm); }
  .wbar { min-width: 110px; }
}
</style>
