<script setup>
// Marco de la app: la franja del proveedor del calendario, con el nombre del restaurante,
// las pestañas de las cinco pantallas, el rol y el sello de datos de demostración.
import { computed } from "vue";
import { useRoute } from "vue-router";
import { CalendarCheck, ShoppingBasket, ClipboardCheck, ChartColumn, Settings } from "lucide-vue-next";
import { store } from "./store.js";
import { sesion, cerrarSesion } from "./data/api.js";
import { useRouter } from "vue-router";
import { LogOut } from "lucide-vue-next";
import { RESTAURANTE } from "./data/demo.js";
import AsistenteFlotante from "./components/AsistenteFlotante.vue";

const route = useRoute();
const router = useRouter();
const salir = () => { cerrarSesion(); router.push({ name: "login" }); };
const tabs = [
  { to: "/", label: "Plan del día", icon: CalendarCheck },
  { to: "/compras", label: "Compras", icon: ShoppingBasket },
  { to: "/cierre", label: "Cierre del día", icon: ClipboardCheck },
  { to: "/indicadores", label: "Indicadores", icon: ChartColumn, soloAdmin: true },
  { to: "/administracion", label: "Administración", icon: Settings, soloAdmin: true },
];
const visibles = computed(() => tabs.filter((t) => !t.soloAdmin || store.rol === "Administrador"));
</script>

<template>
  <a class="skip" href="#contenido">Saltar al contenido</a>
  <header v-if="sesion.usuario" class="band">
    <div class="band__inner">
      <div class="brand">
        <span class="brand__name num">{{ RESTAURANTE }}</span>
        <span class="brand__sub">Plan de cocina · Pamplona</span>
      </div>
      <nav class="tabs" aria-label="Pantallas">
        <RouterLink v-for="t in visibles" :key="t.to" :to="t.to" class="tab" :class="{ 'is-active': route.path === t.to }"
          :aria-current="route.path === t.to ? 'page' : undefined">
          <component :is="t.icon" :size="18" :stroke-width="2.2" aria-hidden="true" />
          <span>{{ t.label }}</span>
        </RouterLink>
      </nav>
      <div class="side">
        <p class="who"><strong>{{ sesion.usuario.nombre }}</strong><span>{{ store.rol }}</span></p>
        <button type="button" class="btn btn--small out" @click="salir"><LogOut :size="16" aria-hidden="true" /> Salir</button>
        <span class="stamp" title="Todos los datos son inventados para mostrar la interfaz">Datos de demostración</span>
      </div>
    </div>
  </header>
  <main id="contenido" :class="sesion.usuario ? 'page' : ''">
    <RouterView />
  </main>
  <AsistenteFlotante v-if="sesion.usuario" />
</template>

<style scoped>
.skip { position: absolute; left: -999px; top: 8px; background: var(--sheet); padding: 8px 12px; z-index: 10; }
.skip:focus { left: 8px; }
.band { background: var(--band); color: var(--band-ink); border-bottom: 4px solid var(--band-deep); }
.band__inner { max-width: 1440px; margin: 0 auto; padding: 0 var(--s-6); display: flex; align-items: stretch; gap: var(--s-6); min-height: 68px; }
.brand { display: flex; flex-direction: column; justify-content: center; padding-right: var(--s-5); border-right: 1px solid rgba(255, 255, 255, 0.22); }
.brand__name { font-size: 1.6rem; line-height: 1; letter-spacing: 0.02em; text-transform: uppercase; }
.brand__sub { font-size: var(--t-xs); color: var(--band-ink-2); letter-spacing: 0.04em; }
.tabs { display: flex; align-items: flex-end; gap: 2px; flex: 1; overflow-x: auto; }
.tab {
  display: inline-flex; align-items: center; gap: 8px; padding: 10px 16px 12px; margin-top: 12px;
  color: var(--band-ink-2); text-decoration: none; white-space: nowrap;
  font-family: var(--f-display); font-weight: 700; font-size: 1.05rem; text-transform: uppercase; letter-spacing: 0.05em;
  border-radius: var(--r-md) var(--r-md) 0 0; transition: background 160ms var(--ease-out), color 160ms var(--ease-out);
}
.tab:hover { color: var(--band-ink); background: rgba(255, 255, 255, 0.08); }
.tab.is-active { background: var(--wall); color: var(--ink); }
.tab:focus-visible { outline-color: var(--band-ink); }
.side { display: flex; align-items: center; gap: var(--s-4); }
.who { display: grid; line-height: 1.2; text-align: right; font-size: var(--t-sm); }
.who span { color: var(--band-ink-2); font-size: var(--t-xs); }
.out { background: transparent; color: var(--band-ink); border-color: rgba(255, 255, 255, 0.5); }
.out:hover { background: rgba(255, 255, 255, 0.12); }
.stamp { font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; font-size: var(--t-xs);
  padding: 4px 8px; border: 2px solid #ffb3bf; color: #ffd6dd; border-radius: var(--r-sm); transform: rotate(-3deg); white-space: nowrap; }
.page { max-width: 1440px; margin: 0 auto; padding: var(--s-6); }
@media (max-width: 1280px) {
  .band__inner { flex-wrap: wrap; gap: var(--s-3); padding: var(--s-2) var(--s-4) 0; }
  .brand { border: 0; }
  .side { margin-left: auto; }
  .tabs { order: 3; flex-basis: 100%; }
  .page { padding: var(--s-4); }
}
</style>
