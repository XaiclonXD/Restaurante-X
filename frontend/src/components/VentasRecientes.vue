<script setup>
// Ventas de los días anteriores, por plato (datos de la base). Mapa de calor: cuanto más oscuro el azul,
// más vendió ese plato frente a su mejor día de la ventana. Sirve para ver de un vistazo qué cambió
// y comparar con lo que el modelo sugiere más abajo.
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { animate, stagger } from "animejs";
import { ChevronDown, WifiOff } from "lucide-vue-next";
import { ventasRango } from "../data/api.js";

const VENTANAS = [7, 14, 28];
const dias = ref(14);
const abierto = ref(true);
const estado = ref("cargando");   // cargando | listo | vacio | error
const datos = ref(null);
const tabla = ref(null);

const DIA = new Intl.DateTimeFormat("es-CO", { weekday: "narrow", timeZone: "UTC" });
const LARGO = new Intl.DateTimeFormat("es-CO", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
const fecha = (iso) => new Date(`${iso}T00:00:00Z`);
const finDeSemana = (iso) => [0, 6].includes(fecha(iso).getUTCDay());
const n = (x) => new Intl.NumberFormat("es-CO").format(x);

async function cargar() {
  estado.value = "cargando";
  try {
    const ultima = await ventasRango();                       // sin fechas: las últimas 14 con ventas → da la última fecha
    const fin = ultima.fechas[ultima.fechas.length - 1];
    const ini = new Date(fecha(fin).getTime() - (dias.value - 1) * 86400000).toISOString().slice(0, 10);
    datos.value = dias.value === 14 ? ultima : await ventasRango(ini, fin);
    estado.value = datos.value.totales && Object.keys(datos.value.totales).length ? "listo" : "vacio";
  } catch {
    estado.value = "error";
  }
  await nextTick();
  if (estado.value === "listo" && tabla.value && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    animate(tabla.value.querySelectorAll("tbody tr"), { opacity: [0, 1], translateY: [6, 0], duration: 320, delay: stagger(35), ease: "outQuad" });
  }
}
onMounted(cargar);
watch(dias, cargar);

const maxPlato = computed(() => Object.fromEntries((datos.value?.platos || []).map((p) => [
  p.id, Math.max(1, ...datos.value.fechas.map((f) => datos.value.ventas[f]?.[p.id] ?? 0))])));
const calor = (id, f) => {
  const v = datos.value.ventas[f]?.[id];
  return v == null ? 0 : v / maxPlato.value[id];
};
const totalPlato = (id) => datos.value.fechas.reduce((s, f) => s + (datos.value.ventas[f]?.[id] ?? 0), 0);
const totalDia = (f) => datos.value.totales[f];
const maxDia = computed(() => Math.max(1, ...Object.values(datos.value?.totales || { x: 1 })));
const rango = computed(() => (datos.value ? `${LARGO.format(fecha(datos.value.fechas[0]))} al ${LARGO.format(fecha(datos.value.fechas.at(-1)))}` : ""));
</script>

<template>
  <section class="vr sheet" aria-labelledby="t-vr">
    <header class="vr__head">
      <button type="button" class="vr__toggle" :aria-expanded="abierto" aria-controls="vr-cuerpo" @click="abierto = !abierto">
        <ChevronDown :size="18" aria-hidden="true" class="vr__chev" :class="{ 'is-open': abierto }" />
        <h2 id="t-vr">Ventas de los días anteriores</h2>
      </button>
      <span v-if="datos?.origen === 'sintetico'" class="vr__demo">Datos de demostración</span>
      <label v-if="abierto" class="vr__sel">
        <span class="sr">Días a mostrar</span>
        <select v-model.number="dias">
          <option v-for="d in VENTANAS" :key="d" :value="d">Últimos {{ d }} días</option>
        </select>
      </label>
    </header>

    <div v-show="abierto" id="vr-cuerpo" class="vr__body">
      <p v-if="estado === 'cargando'" class="vr__msg" role="status">Cargando ventas…</p>
      <p v-else-if="estado === 'error'" class="vr__msg vr__msg--off" role="status"><WifiOff :size="16" aria-hidden="true" /> No se pudieron cargar las ventas (¿está corriendo el servidor?).</p>
      <p v-else-if="estado === 'vacio'" class="vr__msg">Todavía no hay ventas registradas en estos días.</p>
      <template v-else>
        <p class="vr__sub">Del {{ rango }}. Más oscuro = más vendido, comparado con el mejor día de ese plato.</p>
        <div class="vr__scroll">
          <table ref="tabla" class="vr__tabla">
            <caption class="sr">Porciones vendidas por plato y día</caption>
            <thead>
              <tr>
                <th scope="col" class="vr__plato">Plato</th>
                <th v-for="f in datos.fechas" :key="f" scope="col" class="vr__dia" :class="{ 'is-fin': finDeSemana(f) }" :title="LARGO.format(fecha(f))">
                  <span class="vr__ini">{{ DIA.format(fecha(f)) }}</span><span class="num">{{ fecha(f).getUTCDate() }}</span>
                </th>
                <th scope="col" class="vr__tot">Total</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in datos.platos" :key="p.id">
                <th scope="row" class="vr__plato">{{ p.nombre }}</th>
                <td v-for="f in datos.fechas" :key="f" class="vr__celda num" :class="{ 'is-fin': finDeSemana(f) }"
                  :style="{ '--h': calor(p.id, f) }" :title="`${p.nombre}, ${LARGO.format(fecha(f))}: ${datos.ventas[f]?.[p.id] ?? 'sin dato'}`">
                  {{ datos.ventas[f]?.[p.id] ?? "–" }}
                </td>
                <td class="vr__tot num">{{ n(totalPlato(p.id)) }}</td>
              </tr>
            </tbody>
            <tfoot>
              <tr>
                <th scope="row" class="vr__plato">Total del día</th>
                <td v-for="f in datos.fechas" :key="f" class="vr__totdia num" :class="{ 'is-fin': finDeSemana(f) }">
                  <span class="vr__barwrap" aria-hidden="true"><span class="vr__barra" :style="{ height: `${((totalDia(f) ?? 0) / maxDia) * 30}px` }"></span></span>
                  {{ totalDia(f) ?? "–" }}
                </td>
                <td class="vr__tot num">{{ n(Object.values(datos.totales).reduce((a, b) => a + b, 0)) }}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </template>
    </div>
  </section>
</template>

<style scoped>
.vr { padding: var(--s-4) var(--s-5); }
.vr__head { display: flex; align-items: center; gap: var(--s-3); flex-wrap: wrap; }
.vr__toggle { display: inline-flex; align-items: center; gap: var(--s-2); background: none; border: 0; padding: 0; cursor: pointer; color: inherit; font: inherit; }
.vr__toggle h2 { font-size: 1.35rem; text-transform: uppercase; }
.vr__toggle:focus-visible { outline: 3px solid var(--band); outline-offset: 3px; }
.vr__chev { transition: transform 200ms var(--ease-out); transform: rotate(-90deg); }
.vr__chev.is-open { transform: rotate(0); }
.vr__demo { font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; font-size: var(--t-xs); padding: 2px 8px; border: 2px solid #c25b6b; color: #9a2f41; border-radius: var(--r-sm); }
.vr__sel { margin-left: auto; }
.vr__sel select { min-height: 36px; padding: 0 var(--s-3); border: 1px solid var(--rule-strong); border-radius: var(--r-md); background: var(--sheet); font: inherit; }
.vr__body { margin-top: var(--s-3); }
.vr__sub, .vr__msg { color: var(--ink-2); font-size: var(--t-sm); margin-bottom: var(--s-2); }
.vr__msg--off { display: flex; gap: var(--s-2); align-items: center; color: var(--warn); }
.vr__scroll { overflow-x: auto; }
.vr__tabla { border-collapse: collapse; width: 100%; font-size: var(--t-sm); }
.vr__tabla th, .vr__tabla td { padding: 6px 4px; text-align: center; border-bottom: 1px solid var(--rule); min-width: 34px; }
.vr__plato { position: sticky; left: 0; background: var(--sheet); text-align: left !important; white-space: nowrap; padding-right: var(--s-4) !important; z-index: 1; font-weight: 600; }
.vr__dia { font-weight: 500; color: var(--ink-2); line-height: 1.1; }
.vr__ini { display: block; font-size: var(--t-xs); text-transform: uppercase; }
.is-fin { background-image: linear-gradient(rgba(20, 23, 28, 0.035), rgba(20, 23, 28, 0.035)); }
.vr__celda { background: color-mix(in srgb, var(--band) calc(var(--h, 0) * 38%), transparent); font-variant-numeric: tabular-nums; }
.vr__tot { font-weight: 700; padding-left: var(--s-3) !important; border-left: 2px solid var(--rule-strong); font-variant-numeric: tabular-nums; }
.vr__tabla tfoot th, .vr__tabla tfoot td { border-bottom: 0; border-top: 2px solid var(--rule-strong); font-weight: 700; vertical-align: bottom; }
.vr__barwrap { display: flex; align-items: flex-end; justify-content: center; height: 32px; margin-bottom: 2px; }
.vr__barra { display: block; width: 10px; background: var(--band); opacity: 0.55; border-radius: 2px 2px 0 0; }
.sr { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }
@media (prefers-reduced-motion: reduce) { .vr__chev { transition: none; } }
</style>
