<script setup>
import { reactive, ref, computed, nextTick } from "vue";
import { Plus } from "lucide-vue-next";
import { admin, slug, CATEGORIAS } from "./adminState.js";
import { cop, n, n1 } from "../../lib/format.js";

const form = reactive({ nombre: "", categoria: CATEGORIAS[0], precio: "" });
const error = ref("");
const aviso = ref("");
const nombreInput = ref(null);

function clampK(p) {
  const v = Number(p.k);
  p.k = Number.isFinite(v) ? Math.min(2, Math.max(0, Math.round(v * 10) / 10)) : 1;
}

const precioNum = computed(() => Number(String(form.precio).replace(/\./g, "").replace(",", ".")));

async function agregar() {
  error.value = ""; aviso.value = "";
  const nombre = form.nombre.trim();
  if (!nombre) { error.value = "Escriba el nombre del plato."; return; }
  if (admin.platos.some((p) => p.nombre.toLowerCase() === nombre.toLowerCase())) { error.value = "Ya existe un plato con ese nombre."; return; }
  if (!(precioNum.value > 0)) { error.value = "Escriba un precio mayor que cero, en pesos."; return; }
  const id = slug(nombre, admin.platos.map((p) => p.id));
  admin.platos.push({ id, nombre, categoria: form.categoria, precio: Math.round(precioNum.value), base: null, error: null, k: 1.0, receta: {}, nuevo: true });
  aviso.value = `Se agregó «${nombre}». Sin ventas registradas todavía: el modelo lo empezará a predecir cuando haya historia.`;
  form.nombre = ""; form.precio = "";
  await nextTick();
  nombreInput.value?.focus();
}
</script>

<template>
  <div class="platos">
    <p class="intro">
      <strong>Porciones sugeridas = predicción + k × error típico.</strong>
      Más alto: menos platos agotados; más bajo: menos desperdicio.
    </p>

    <div class="scroll">
      <table class="table">
        <caption class="sr-only">Platos del menú con su demanda base, error típico y factor de seguridad k</caption>
        <thead>
          <tr>
            <th scope="col">Plato</th>
            <th scope="col">Categoría</th>
            <th scope="col" class="right">Precio</th>
            <th scope="col" class="right" title="Porciones de un día laboral de clases con buen clima">Demanda base</th>
            <th scope="col" class="right">Error típico</th>
            <th scope="col" class="right">Factor k</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in admin.platos" :key="p.id">
            <th scope="row" class="name">
              {{ p.nombre }}
              <span v-if="p.nuevo" class="tag">Nuevo</span>
            </th>
            <td>{{ p.categoria }}</td>
            <td class="right">{{ cop(p.precio) }}</td>
            <td class="right">
              <template v-if="p.base != null"><span class="num big">{{ n(p.base) }}</span> <span class="muted">porc./día</span></template>
              <span v-else class="muted">Sin historia</span>
            </td>
            <td class="right">
              <template v-if="p.error != null"><span class="num big">± {{ n(p.error) }}</span> <span class="muted">porc.</span></template>
              <span v-else class="muted">—</span>
            </td>
            <td class="right">
              <label class="k">
                <span class="sr-only">Factor k de {{ p.nombre }}</span>
                <input v-model.number="p.k" class="input k__input num" type="number" min="0" max="2" step="0.1"
                  inputmode="decimal" @change="clampK(p)" />
              </label>
              <span v-if="p.error != null" class="k__extra muted">+{{ n1(p.k * p.error) }} porc.</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <form class="add" @submit.prevent="agregar" aria-labelledby="add-plato-t">
      <h3 id="add-plato-t" class="add__t">Agregar un plato</h3>
      <div class="add__row">
        <label class="field add__nombre">
          <span>Nombre</span>
          <input ref="nombreInput" v-model="form.nombre" class="input" type="text" autocomplete="off" placeholder="Ej.: Arepa de huevo" />
        </label>
        <label class="field">
          <span>Categoría</span>
          <select v-model="form.categoria" class="input">
            <option v-for="c in CATEGORIAS" :key="c">{{ c }}</option>
          </select>
        </label>
        <label class="field add__precio">
          <span>Precio (COP)</span>
          <input v-model="form.precio" class="input" type="text" inputmode="numeric" placeholder="12.000" />
        </label>
        <button class="btn btn--primary" type="submit"><Plus :size="18" aria-hidden="true" /> Agregar</button>
      </div>
      <p v-if="error" class="msg msg--bad" role="alert">{{ error }}</p>
      <p v-if="aviso" class="msg" role="status">{{ aviso }}</p>
    </form>
  </div>
</template>

<style scoped>
.platos { display: grid; gap: var(--s-5); }
.intro { max-width: 70ch; color: var(--ink-2); }
.intro strong { color: var(--ink); }
.scroll { overflow-x: auto; }
.name { text-align: left; font-weight: 700; padding: var(--s-3); border-bottom: 1px solid var(--rule); }
.big { font-size: 1.25rem; }
.tag { margin-left: var(--s-2); font-family: var(--f-display); font-size: var(--t-xs); text-transform: uppercase; letter-spacing: 0.06em;
  border: 1.5px solid var(--ink-2); color: var(--ink-2); padding: 0 6px; border-radius: var(--r-sm); }
.k { display: inline-block; }
.k__input { width: 78px; text-align: right; font-size: 1.1rem; }
.k__extra { display: block; font-size: var(--t-xs); margin-top: 2px; }
.add { display: grid; gap: var(--s-3); padding-top: var(--s-4); border-top: 1px solid var(--rule); }
.add__t { font-size: var(--t-lg); text-transform: uppercase; letter-spacing: 0.04em; }
.add__row { display: flex; flex-wrap: wrap; gap: var(--s-3); align-items: end; }
.add__nombre { flex: 1 1 240px; }
.add__precio input { width: 140px; }
.msg { font-size: var(--t-sm); }
.msg--bad { color: var(--bad); font-weight: 700; }
</style>
