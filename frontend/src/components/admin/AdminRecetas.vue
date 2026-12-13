<script setup>
import { ref, computed, reactive } from "vue";
import { Plus, Trash2 } from "lucide-vue-next";
import { admin } from "./adminState.js";
import { INSUMOS } from "../../data/demo.js";

const platoId = ref(admin.platos[0].id);
const plato = computed(() => admin.platos.find((p) => p.id === platoId.value));

const filas = computed(() =>
  Object.entries(plato.value?.receta || {})
    .map(([id, cantidad]) => ({ id, cantidad, ...INSUMOS[id] }))
    .sort((a, b) => a.grupo.localeCompare(b.grupo, "es") || a.nombre.localeCompare(b.nombre, "es")),
);
const disponibles = computed(() =>
  Object.entries(INSUMOS)
    .filter(([id]) => !(id in (plato.value?.receta || {})))
    .map(([id, i]) => ({ id, ...i }))
    .sort((a, b) => a.nombre.localeCompare(b.nombre, "es")),
);

const paso = (unidad) => (unidad === "kg" ? 0.01 : 0.05);
function fijar(id, valor) {
  const v = Number(valor);
  if (Number.isFinite(v) && v >= 0) plato.value.receta[id] = Math.round(v * 1000) / 1000;
}
function quitar(id) { delete plato.value.receta[id]; }

const nuevo = reactive({ insumo: "", cantidad: "" });
const error = ref("");
function agregar() {
  error.value = "";
  const v = Number(String(nuevo.cantidad).replace(",", "."));
  if (!nuevo.insumo) { error.value = "Elija un insumo."; return; }
  if (!(v > 0)) { error.value = "Escriba una cantidad por porción mayor que cero."; return; }
  plato.value.receta[nuevo.insumo] = v;
  nuevo.insumo = ""; nuevo.cantidad = "";
}
const unidadNuevo = computed(() => INSUMOS[nuevo.insumo]?.unidad || "");
</script>

<template>
  <div class="recetas">
    <p class="intro">
      Con estas cantidades se arma la lista de compras: porciones del plan × cantidad de cada insumo por porción.
    </p>

    <label class="field pick">
      <span>Plato</span>
      <select v-model="platoId" class="input">
        <option v-for="p in admin.platos" :key="p.id" :value="p.id">{{ p.nombre }}</option>
      </select>
    </label>

    <div v-if="filas.length" class="scroll">
      <table class="table">
        <caption class="sr-only">Insumos de {{ plato.nombre }} por porción</caption>
        <thead>
          <tr>
            <th scope="col">Insumo</th>
            <th scope="col" class="right">Cantidad por porción</th>
            <th scope="col">Grupo</th>
            <th scope="col"><span class="sr-only">Acciones</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="f in filas" :key="f.id">
            <th scope="row" class="name">{{ f.nombre }}</th>
            <td class="right">
              <label class="qty">
                <span class="sr-only">Cantidad de {{ f.nombre }} por porción, en {{ f.unidad === "kg" ? "kilogramos" : "unidades" }}</span>
                <input :value="f.cantidad" class="input qty__input num" type="number" min="0" :step="paso(f.unidad)"
                  inputmode="decimal" @change="fijar(f.id, $event.target.value)" />
                <span class="qty__u">{{ f.unidad }}</span>
              </label>
            </td>
            <td>{{ f.grupo }}</td>
            <td class="right">
              <button class="btn btn--small" type="button" @click="quitar(f.id)">
                <Trash2 :size="16" aria-hidden="true" /> Quitar<span class="sr-only"> {{ f.nombre }}</span>
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="empty">Este plato todavía no tiene receta. Agregue sus insumos abajo.</p>

    <form class="add" @submit.prevent="agregar" aria-labelledby="add-ins-t">
      <h3 id="add-ins-t" class="add__t">Agregar insumo a {{ plato.nombre }}</h3>
      <div class="add__row">
        <label class="field">
          <span>Insumo</span>
          <select v-model="nuevo.insumo" class="input">
            <option value="" disabled>Elija…</option>
            <option v-for="i in disponibles" :key="i.id" :value="i.id">{{ i.nombre }} ({{ i.unidad }})</option>
          </select>
        </label>
        <label class="field">
          <span>Cantidad por porción{{ unidadNuevo ? ` (${unidadNuevo})` : "" }}</span>
          <input v-model="nuevo.cantidad" class="input" type="text" inputmode="decimal" placeholder="0,05" />
        </label>
        <button class="btn btn--primary" type="submit"><Plus :size="18" aria-hidden="true" /> Agregar</button>
      </div>
      <p v-if="error" class="msg--bad" role="alert">{{ error }}</p>
    </form>
  </div>
</template>

<style scoped>
.recetas { display: grid; gap: var(--s-5); }
.intro { max-width: 70ch; color: var(--ink-2); }
.pick { max-width: 320px; }
.scroll { overflow-x: auto; }
.name { text-align: left; font-weight: 700; padding: var(--s-3); border-bottom: 1px solid var(--rule); }
.qty { display: inline-flex; align-items: center; gap: var(--s-2); }
.qty__input { width: 96px; text-align: right; font-size: 1.1rem; }
.qty__u { width: 2.5em; text-align: left; color: var(--ink-2); }
.empty { padding: var(--s-4); background: var(--sheet-2); color: var(--ink-2); }
.add { display: grid; gap: var(--s-3); padding-top: var(--s-4); border-top: 1px solid var(--rule); }
.add__t { font-size: var(--t-lg); text-transform: uppercase; letter-spacing: 0.04em; }
.add__row { display: flex; flex-wrap: wrap; gap: var(--s-3); align-items: end; }
.msg--bad { color: var(--bad); font-weight: 700; font-size: var(--t-sm); }
</style>
