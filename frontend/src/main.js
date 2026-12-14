import { createApp } from "vue";
import App from "./App.vue";
import { router } from "./router.js";
import { cargarModelo, hidratarCierres, restaurarSesion, sesion } from "./data/api.js";
import { HOY } from "./data/demo.js";
import "./styles/fonts.css";
import "./styles/tokens.css";
import "./styles/base.css";

restaurarSesion();
if (sesion.token) { await cargarModelo(HOY); await hidratarCierres(HOY); }
createApp(App).use(router).mount("#app");
