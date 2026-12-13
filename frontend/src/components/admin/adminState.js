// Copia local (solo en esta sesión de la página) de los datos que se editan en Administración.
// No toca demo.js ni el store: al recargar la página todo vuelve a los datos de demostración.
// Cuando exista la API, estas funciones se reemplazan por llamadas a ella.
import { reactive } from "vue";
import { PLATOS, PERIODOS, EVENTOS, FESTIVOS } from "../../data/demo.js";

const clone = (x) => JSON.parse(JSON.stringify(x));

export const admin = reactive({
  platos: clone(PLATOS),
  periodos: clone(PERIODOS).map((p) => ({ ...p, tipo: p.id })),
  eventos: clone(EVENTOS),
  festivos: Object.entries(FESTIVOS).map(([fecha, nombre]) => ({ fecha, nombre })),
});

/** "Arepa de choclo" → "arepa_de_choclo" (sin tildes), único dentro de la lista. */
export function slug(texto, existentes) {
  const base = texto
    .normalize("NFD").replace(/[̀-ͯ]/g, "")
    .toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "plato";
  let id = base;
  for (let i = 2; existentes.includes(id); i++) id = `${base}_${i}`;
  return id;
}

export const CATEGORIAS = [...new Set(PLATOS.map((p) => p.categoria))];
