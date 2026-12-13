<script setup>
// Carga de ventas (CU-01): elegir archivo → validar → resolver platos desconocidos y
// fechas ya cargadas → confirmar. En la demo nada se guarda.
import { ref, computed, reactive } from "vue";
import { Upload, Download, CircleCheck, CircleX, TriangleAlert, FileUp } from "lucide-vue-next";
import { admin } from "./adminState.js";
import { leerVentas, plantilla } from "./ventasCsv.js";
import { HOY, addDays, historia } from "../../data/demo.js";
import { n, fechaCorta, anio, fechaLarga } from "../../lib/format.js";

// Fechas que el sistema ya tiene (historia de demostración).
const cargadas = new Set(historia().map((d) => d.fecha));

const archivo = ref(null);       // { nombre, tamano }
const fatal = ref("");
const filas = ref([]);
const mapeo = reactive({});      // clave del plato desconocido → id del plato o "__ignorar"
const repetidas = ref("omitir"); // qué hacer con fechas ya cargadas: "reemplazar" | "omitir"
const arrastrando = ref(false);
const confirmado = ref(null);
const input = ref(null);

function reiniciar() {
  fatal.value = ""; filas.value = []; confirmado.value = null;
  for (const k of Object.keys(mapeo)) delete mapeo[k];
}

async function abrir(file) {
  reiniciar();
  if (!file) return;
  archivo.value = { nombre: file.name, tamano: file.size };
  if (!/\.csv$/i.test(file.name)) { fatal.value = "Solo se aceptan archivos .csv. Desde Excel: Archivo › Guardar como › CSV."; return; }
  const texto = await file.text();
  const r = leerVentas(texto, admin.platos);
  if (r.fatal) { fatal.value = r.fatal; return; }
  for (const f of r.filas) if (f.fecha && f.fecha > HOY) f.errores.push("la fecha es posterior a hoy");
  filas.value = r.filas;
}
function alElegir(e) { abrir(e.target.files?.[0]); e.target.value = ""; }
function alSoltar(e) { arrastrando.value = false; abrir(e.dataTransfer?.files?.[0]); }

// ---------- análisis ----------
const conError = computed(() => filas.value.filter((f) => f.errores.length));
const sanas = computed(() => filas.value.filter((f) => !f.errores.length));

const desconocidos = computed(() => {
  const m = new Map();
  for (const f of sanas.value) if (!f.platoId) {
    const d = m.get(f.clave) || { clave: f.clave, texto: f.platoTxt, filas: 0 };
    d.filas++; m.set(f.clave, d);
  }
  return [...m.values()];
});
const pendientes = computed(() => desconocidos.value.filter((d) => !mapeo[d.clave]).length);

/** Plato final de una fila sana (tras el mapeo), o null si se ignora / falta decidir. */
const platoFinal = (f) => f.platoId || (mapeo[f.clave] && mapeo[f.clave] !== "__ignorar" ? mapeo[f.clave] : null);

// Repetidas dentro del archivo: misma fecha y mismo plato. Se toma la primera.
const duplicados = computed(() => {
  const vistos = new Set(); const out = [];
  for (const f of sanas.value) {
    const id = platoFinal(f) || "?" + f.clave;
    const k = `${f.fecha}|${id}`;
    if (vistos.has(k)) out.push(f); else vistos.add(k);
  }
  return out;
});
const esDuplicada = computed(() => new Set(duplicados.value.map((f) => f.linea)));

const fechasArchivo = computed(() => [...new Set(sanas.value.map((f) => f.fecha))].sort());
const fechasYaCargadas = computed(() => fechasArchivo.value.filter((f) => cargadas.has(f)));

const aCargar = computed(() => sanas.value.filter((f) =>
  platoFinal(f) && !esDuplicada.value.has(f.linea) && !(repetidas.value === "omitir" && cargadas.has(f.fecha))));

const puedeConfirmar = computed(() => aCargar.value.length > 0 && pendientes.value === 0);

const nombrePlato = (id) => admin.platos.find((p) => p.id === id)?.nombre || id;
const rangoFechas = computed(() => {
  const fs = fechasArchivo.value;
  if (!fs.length) return "";
  if (fs.length === 1) return `${fechaLarga(fs[0])} de ${anio(fs[0])}`;
  return `del ${fechaCorta(fs[0])} ${anio(fs[0])} al ${fechaCorta(fs.at(-1))} ${anio(fs.at(-1))}`;
});

function estado(f) {
  if (f.errores.length) return { tipo: "bad", texto: "Error: " + f.errores.join("; ") };
  if (!f.platoId && !mapeo[f.clave]) return { tipo: "warn", texto: "Plato desconocido" };
  if (!platoFinal(f)) return { tipo: "warn", texto: "Se ignora" };
  if (esDuplicada.value.has(f.linea)) return { tipo: "warn", texto: "Repetida: se omite" };
  if (cargadas.has(f.fecha)) return repetidas.value === "omitir"
    ? { tipo: "warn", texto: "Fecha ya cargada: se omite" }
    : { tipo: "ok", texto: "Reemplaza lo cargado" };
  return { tipo: "ok", texto: "Válida" };
}
const ICONO = { ok: CircleCheck, warn: TriangleAlert, bad: CircleX };

function confirmar() {
  confirmado.value = { filas: aCargar.value.length, fechas: new Set(aCargar.value.map((f) => f.fecha)).size };
}

function descargarPlantilla() {
  const txt = plantilla(admin.platos, [addDays(HOY, -1), HOY]);
  const url = URL.createObjectURL(new Blob([txt], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url; a.download = "plantilla-ventas.csv";
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
const kb = (b) => `${n(Math.max(1, Math.round(b / 1024)))} KB`;
</script>

<template>
  <div class="ventas">
    <div class="intro">
      <p>
        Suba el archivo de ventas que exporta la caja, en formato <strong>CSV</strong> con tres columnas:
        <code>fecha</code>, <code>plato</code> y <code>unidades</code>. El separador puede ser punto y coma o coma.
        Con estas ventas el modelo aprende y se reentrena cada mes.
      </p>
      <button class="btn btn--small" type="button" @click="descargarPlantilla">
        <Download :size="16" aria-hidden="true" /> Descargar plantilla CSV
      </button>
    </div>

    <label class="drop" :class="{ 'is-over': arrastrando }"
      @dragenter.prevent="arrastrando = true" @dragover.prevent="arrastrando = true"
      @dragleave.prevent="arrastrando = false" @drop.prevent="alSoltar">
      <input ref="input" class="sr-only" type="file" accept=".csv,text/csv" @change="alElegir" />
      <Upload :size="28" aria-hidden="true" class="drop__icon" />
      <span class="drop__t">Arrastre aquí el archivo CSV</span>
      <span class="drop__d">o <span class="drop__link">elija un archivo</span> del computador</span>
      <span v-if="archivo" class="drop__file"><FileUp :size="16" aria-hidden="true" /> {{ archivo.nombre }} · {{ kb(archivo.tamano) }}</span>
    </label>

    <p v-if="fatal" class="fatal" role="alert"><CircleX :size="18" aria-hidden="true" /> {{ fatal }}</p>

    <template v-if="filas.length">
      <section class="summary" aria-labelledby="val-t" aria-live="polite">
        <h3 id="val-t" class="sub">Revisión del archivo</h3>
        <dl class="facts">
          <div><dt>Filas listas para cargar</dt><dd class="num">{{ n(aCargar.length) }} <span class="of">de {{ n(filas.length) }}</span></dd></div>
          <div><dt>Fechas cubiertas</dt><dd><span class="num">{{ n(fechasArchivo.length) }}</span> <span class="range">{{ rangoFechas }}</span></dd></div>
          <div><dt>Platos desconocidos</dt><dd class="num">{{ n(desconocidos.length) }}</dd></div>
          <div><dt>Filas repetidas</dt><dd class="num">{{ n(duplicados.length) }}</dd></div>
          <div :class="{ bad: conError.length }"><dt>Filas con errores</dt><dd class="num">{{ n(conError.length) }}</dd></div>
        </dl>

        <div v-if="conError.length" class="block">
          <h4 class="block__t"><CircleX :size="18" aria-hidden="true" class="i-bad" /> Errores (estas filas no se cargan)</h4>
          <ul class="errs">
            <li v-for="f in conError.slice(0, 12)" :key="f.linea"><span class="num">Línea {{ f.linea }}:</span> {{ f.errores.join("; ") }}.</li>
          </ul>
          <p v-if="conError.length > 12" class="muted small">…y {{ n(conError.length - 12) }} errores más.</p>
        </div>

        <div v-if="desconocidos.length" class="block">
          <h4 class="block__t"><TriangleAlert :size="18" aria-hidden="true" class="i-warn" /> Platos que no están en el menú</h4>
          <p class="small">Puede asignar cada nombre a un plato existente (por ejemplo, si en la caja tiene otro nombre) o ignorar esas filas.</p>
          <div class="maps">
            <label v-for="d in desconocidos" :key="d.clave" class="map">
              <span class="map__from">«{{ d.texto }}» <span class="muted">({{ n(d.filas) }} {{ d.filas === 1 ? "fila" : "filas" }})</span></span>
              <span class="sr-only">Asignar «{{ d.texto }}» a</span>
              <select v-model="mapeo[d.clave]" class="input" :aria-invalid="!mapeo[d.clave]">
                <option :value="undefined" disabled>Elija qué hacer…</option>
                <option v-for="p in admin.platos" :key="p.id" :value="p.id">Es «{{ p.nombre }}»</option>
                <option value="__ignorar">Ignorar estas filas</option>
              </select>
            </label>
          </div>
        </div>

        <div v-if="duplicados.length" class="block">
          <h4 class="block__t"><TriangleAlert :size="18" aria-hidden="true" class="i-warn" /> Filas repetidas en el archivo</h4>
          <p class="small">
            Misma fecha y mismo plato más de una vez (líneas {{ duplicados.slice(0, 10).map((f) => f.linea).join(", ") }}{{ duplicados.length > 10 ? "…" : "" }}).
            Se toma solo la primera de cada una.
          </p>
        </div>

        <fieldset v-if="fechasYaCargadas.length" class="block radios">
          <legend class="block__t"><TriangleAlert :size="18" aria-hidden="true" class="i-warn" /> {{ n(fechasYaCargadas.length) }} {{ fechasYaCargadas.length === 1 ? "fecha ya tiene" : "fechas ya tienen" }} ventas cargadas</legend>
          <p class="small">{{ fechasYaCargadas.slice(0, 6).map((f) => fechaCorta(f)).join(", ") }}{{ fechasYaCargadas.length > 6 ? "…" : "" }}. ¿Qué hacemos con ellas?</p>
          <label class="radio"><input v-model="repetidas" type="radio" value="omitir" /> Omitir: dejar las ventas que ya están</label>
          <label class="radio"><input v-model="repetidas" type="radio" value="reemplazar" /> Reemplazar con las de este archivo</label>
        </fieldset>
      </section>

      <section aria-labelledby="prev-t" class="preview">
        <h3 id="prev-t" class="sub">Primeras {{ Math.min(10, filas.length) }} filas</h3>
        <div class="scroll">
          <table class="table">
            <thead>
              <tr>
                <th scope="col" class="right">Línea</th>
                <th scope="col">Fecha</th>
                <th scope="col">Plato en el archivo</th>
                <th scope="col">Plato del menú</th>
                <th scope="col" class="right">Unidades</th>
                <th scope="col">Estado</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="f in filas.slice(0, 10)" :key="f.linea">
                <td class="right muted">{{ f.linea }}</td>
                <td>{{ f.fecha ? `${fechaCorta(f.fecha)} ${anio(f.fecha)}` : f.fechaTxt || "—" }}</td>
                <td>{{ f.platoTxt || "—" }}</td>
                <td>{{ platoFinal(f) ? nombrePlato(platoFinal(f)) : "—" }}</td>
                <td class="right num">{{ f.unidades ?? "—" }}</td>
                <td>
                  <span class="st" :class="'st--' + estado(f).tipo">
                    <component :is="ICONO[estado(f).tipo]" :size="16" aria-hidden="true" />
                    {{ estado(f).texto }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <div class="confirm">
        <button class="btn btn--primary" type="button" :disabled="!puedeConfirmar" @click="confirmar">Confirmar carga</button>
        <p v-if="pendientes" class="small">Falta decidir qué hacer con {{ n(pendientes) }} {{ pendientes === 1 ? "plato desconocido" : "platos desconocidos" }}.</p>
        <p v-else-if="!aCargar.length" class="small">No hay filas para cargar.</p>
      </div>
      <p v-if="confirmado" class="ok" role="status">
        <CircleCheck :size="18" aria-hidden="true" />
        Carga lista: {{ n(confirmado.filas) }} filas de {{ n(confirmado.fechas) }} {{ confirmado.fechas === 1 ? "día" : "días" }}.
        Es una demostración: no se guardó nada.
      </p>
    </template>
  </div>
</template>

<style scoped>
.ventas { display: grid; gap: var(--s-5); }
.intro { display: flex; gap: var(--s-5); align-items: flex-start; justify-content: space-between; flex-wrap: wrap; }
.intro p { max-width: 68ch; color: var(--ink-2); }
code { font-family: ui-monospace, Consolas, monospace; font-size: 0.92em; background: var(--sheet-2); padding: 0 4px; border-radius: var(--r-sm); color: var(--ink); }

.drop {
  display: grid; justify-items: center; gap: var(--s-1); text-align: center; cursor: pointer;
  padding: var(--s-6) var(--s-4); border: 2px dashed #8a94a3; border-radius: var(--r-sm); background: var(--sheet-2);
  transition: background 160ms var(--ease-out), border-color 160ms var(--ease-out);
}
.drop:hover, .drop.is-over { border-color: var(--action); background: var(--action-tint); }
.drop:focus-within { outline: 3px solid var(--action); outline-offset: 2px; }
.drop__icon { color: var(--ink-2); }
.drop__t { font-family: var(--f-display); font-weight: 700; font-size: var(--t-lg); text-transform: uppercase; letter-spacing: 0.04em; }
.drop__d { color: var(--ink-2); font-size: var(--t-sm); }
.drop__link { color: var(--action); text-decoration: underline; text-underline-offset: 3px; font-weight: 700; }
.drop__file { display: inline-flex; align-items: center; gap: var(--s-1); margin-top: var(--s-2); font-size: var(--t-sm); font-weight: 700; }

.fatal, .ok { display: flex; gap: var(--s-2); align-items: flex-start; padding: var(--s-3); border-radius: var(--r-sm); font-weight: 700; }
.fatal { background: var(--bad-tint); color: var(--bad); }
.ok { background: var(--ok-tint); color: #1f5a37; }

.sub { font-size: var(--t-lg); text-transform: uppercase; letter-spacing: 0.04em; }
.summary { display: grid; gap: var(--s-4); }
.facts { display: flex; flex-wrap: wrap; margin: 0; border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); }
.facts > div { padding: var(--s-3) var(--s-5); border-left: 1px solid var(--rule); }
.facts > div:first-child { padding-left: 0; border-left: 0; }
.facts dt { font-size: var(--t-xs); color: var(--ink-2); font-weight: 700; }
.facts dd { margin: 0; font-size: var(--t-xl); line-height: 1.1; }
.facts .bad dd { color: var(--bad); }
.of, .range { font-family: var(--f-body); font-weight: 400; font-size: var(--t-sm); color: var(--ink-2); }

.block { display: grid; gap: var(--s-2); padding: 0; margin: 0; border: 0; }
.block__t { display: flex; align-items: center; gap: var(--s-2); font-family: var(--f-display); font-weight: 700; font-size: 1.1rem; padding: 0; }
.i-bad { color: var(--bad); }
.i-warn { color: var(--warn); }
.small { font-size: var(--t-sm); color: var(--ink-2); }
.errs { margin: 0; padding-left: var(--s-5); font-size: var(--t-sm); }
.maps { display: grid; gap: var(--s-2); }
.map { display: grid; grid-template-columns: minmax(180px, 280px) minmax(200px, 320px); gap: var(--s-3); align-items: center; }
.map__from { font-weight: 700; }
.radios { gap: var(--s-2); }
.radio { display: flex; gap: var(--s-2); align-items: center; min-height: 32px; cursor: pointer; }
.radio input { width: 18px; height: 18px; accent-color: var(--action); }

.preview { display: grid; gap: var(--s-3); }
.scroll { overflow-x: auto; }
.st { display: inline-flex; align-items: center; gap: var(--s-1); font-size: var(--t-sm); font-weight: 700; }
.st--ok { color: var(--ok); }
.st--warn { color: #8a4800; }
.st--bad { color: var(--bad); }

.confirm { display: flex; align-items: center; gap: var(--s-4); flex-wrap: wrap; padding-top: var(--s-4); border-top: 1px solid var(--rule); }
@media (max-width: 700px) { .map { grid-template-columns: 1fr; } }
</style>
