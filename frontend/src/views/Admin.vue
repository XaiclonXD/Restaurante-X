<script setup>
// Administración: la contraportada del calendario. A la izquierda el índice de secciones;
// a la derecha la sección elegida. La sección vive en la URL (?s=platos) para poder enlazarla.
import { computed } from "vue";
import { useRoute } from "vue-router";
import { VERSION_MODELO } from "../data/demo.js";
import { fechaLarga, anio } from "../lib/format.js";
import AdminPlatos from "../components/admin/AdminPlatos.vue";
import AdminRecetas from "../components/admin/AdminRecetas.vue";
import AdminVentas from "../components/admin/AdminVentas.vue";
import AdminCalendario from "../components/admin/AdminCalendario.vue";
import AdminEventos from "../components/admin/AdminEventos.vue";
import AdminUsuarios from "../components/admin/AdminUsuarios.vue";

const secciones = [
  { id: "platos", titulo: "Platos", nota: "Menú, precios y margen de seguridad", comp: AdminPlatos },
  { id: "recetas", titulo: "Recetas", nota: "Insumos por porción", comp: AdminRecetas },
  { id: "ventas", titulo: "Cargar ventas", nota: "Archivo CSV de la caja", comp: AdminVentas },
  { id: "calendario", titulo: "Calendario académico", nota: "Periodos de la U y festivos", comp: AdminCalendario },
  { id: "eventos", titulo: "Eventos locales", nota: "Ferias, paros, partidos", comp: AdminEventos },
  { id: "usuarios", titulo: "Usuarios", nota: "Quién entra y qué ve", comp: AdminUsuarios },
];

const route = useRoute();
const activa = computed(() => secciones.find((s) => s.id === route.query.s) || secciones[0]);
const fechaModelo = (iso) => `${fechaLarga(iso)} de ${anio(iso)}`;
</script>

<template>
  <div class="admin sheet">
    <header class="admin__head">
      <h1 class="admin__title">Administración</h1>
      <p class="admin__note">
        Los cambios que haga aquí se ven solo mientras esta página esté abierta: todavía no hay servidor que los guarde.
        Al recargar, vuelven los datos de demostración.
      </p>
    </header>

    <div class="admin__body">
      <nav class="index" aria-label="Secciones de administración">
        <ol class="index__list">
          <li v-for="(s, i) in secciones" :key="s.id">
            <RouterLink :to="{ query: { s: s.id } }" replace class="index__link"
              :class="{ 'is-active': activa.id === s.id }"
              :aria-current="activa.id === s.id ? 'page' : undefined">
              <span class="index__text">
                <span class="index__t">{{ s.titulo }}</span>
                <span class="index__d">{{ s.nota }}</span>
              </span>
            </RouterLink>
          </li>
        </ol>
        <p class="index__model">
          Modelo en uso: <strong>{{ VERSION_MODELO.algoritmo }}</strong> ({{ VERSION_MODELO.version }}),
          entrenado el {{ fechaModelo(VERSION_MODELO.entrenado) }}. Próximo reentrenamiento:
          {{ fechaModelo(VERSION_MODELO.proximo) }}.
        </p>
      </nav>

      <section class="panel" :aria-labelledby="'sec-' + activa.id">
        <h2 :id="'sec-' + activa.id" class="panel__title">{{ activa.titulo }}</h2>
        <KeepAlive>
          <component :is="activa.comp" :key="activa.id" />
        </KeepAlive>
      </section>
    </div>
  </div>
</template>

<style scoped>
.admin { padding: 0; }
.admin__head {
  display: flex; align-items: baseline; justify-content: space-between; gap: var(--s-6); flex-wrap: wrap;
  padding: var(--s-5) var(--s-6) var(--s-4); border-bottom: 2px solid var(--rule-strong);
}
.admin__title { font-size: var(--t-2xl); }
.admin__note { max-width: 62ch; font-size: var(--t-sm); color: var(--ink-2); }

.admin__body { display: grid; grid-template-columns: 280px minmax(0, 1fr); }

.index { border-right: 1px solid var(--rule); padding: var(--s-4) 0 var(--s-5); display: flex; flex-direction: column; gap: var(--s-5); }
.index__list { list-style: none; margin: 0; padding: 0; }
.index__list li + li .index__link { border-top: 1px solid var(--rule); }
.index__link {
  display: block;
  padding: var(--s-3) var(--s-5); color: var(--ink); text-decoration: none;
  transition: background 160ms var(--ease-out);
}
.index__link:hover { background: var(--sheet-2); }
.index__link:focus-visible { outline-offset: -3px; }
.index__text { display: grid; }
.index__t { font-family: var(--f-display); font-weight: 700; font-size: 1.15rem; text-transform: uppercase; letter-spacing: 0.04em; line-height: 1.15; }
.index__d { font-size: var(--t-xs); color: var(--ink-3); }
.index__link.is-active { background: var(--action-tint); }
.index__link.is-active .index__t { text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 4px; }
.index__model { margin: 0 var(--s-5); padding-top: var(--s-4); border-top: 1px solid var(--rule); font-size: var(--t-xs); color: var(--ink-3); }
.index__model strong { color: var(--ink-2); }

.panel { padding: var(--s-5) var(--s-6) var(--s-6); min-width: 0; display: grid; gap: var(--s-4); align-content: start; }
.panel__title { font-size: var(--t-xl); }
.panel__role { font-size: var(--t-sm); padding: var(--s-2) var(--s-3); background: var(--warn-tint); color: var(--ink); border-radius: var(--r-sm); }

@media (max-width: 900px) {
  .admin__body { grid-template-columns: 1fr; }
  .index { border-right: 0; border-bottom: 1px solid var(--rule); }
  .admin__head, .panel { padding-left: var(--s-4); padding-right: var(--s-4); }
}
</style>
