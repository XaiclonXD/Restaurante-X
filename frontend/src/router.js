import { createRouter, createWebHashHistory } from "vue-router";
import PlanDia from "./views/PlanDia.vue";
import { sesion } from "./data/api.js";

export const routes = [
  { path: "/acceso", name: "login", component: () => import("./views/Login.vue"), meta: { titulo: "Iniciar sesión", publica: true } },
  { path: "/", name: "plan", component: PlanDia, meta: { titulo: "Plan del día" } },
  { path: "/compras", name: "compras", component: () => import("./views/Compras.vue"), meta: { titulo: "Lista de compras" } },
  { path: "/cierre", name: "cierre", component: () => import("./views/Cierre.vue"), meta: { titulo: "Cierre del día" } },
  { path: "/asistente", name: "asistente", component: () => import("./views/Asistente.vue"), meta: { titulo: "Asistente" } },
  { path: "/indicadores", name: "indicadores", component: () => import("./views/Indicadores.vue"), meta: { titulo: "Indicadores", soloAdmin: true } },
  { path: "/administracion", name: "admin", component: () => import("./views/Admin.vue"), meta: { titulo: "Administración", soloAdmin: true } },
];

export const router = createRouter({ history: createWebHashHistory(), routes, scrollBehavior: () => ({ top: 0 }) });
router.afterEach((to) => { document.title = `${to.meta.titulo} · Restaurante X`; });

// Sin sesión solo se ve el acceso; el jefe de cocina no entra a las pantallas del administrador.
router.beforeEach((to) => {
  if (!to.meta.publica && !sesion.token) return { name: "login" };
  if (to.name === "login" && sesion.token) return { name: "plan" };
  if (to.meta.soloAdmin && sesion.usuario?.rol !== "administrador") return { name: "plan" };
});
