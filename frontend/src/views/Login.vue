<script setup>
// Acceso al sistema. Las dos cuentas (administrador y jefe de cocina) las crea el administrador.
import { ref } from "vue";
import { useRouter } from "vue-router";
import { LogIn } from "lucide-vue-next";
import { iniciarSesion, cargarModelo, hidratarCierres } from "../data/api.js";
import { HOY, RESTAURANTE } from "../data/demo.js";

const router = useRouter();
const correo = ref("");
const clave = ref("");
const error = ref("");
const cargando = ref(false);

async function entrar() {
  error.value = "";
  cargando.value = true;
  try {
    await iniciarSesion(correo.value, clave.value);
    await cargarModelo(HOY);
    await hidratarCierres(HOY);
    router.push("/");
  } catch (e) {
    error.value = e.status === 0 || e instanceof TypeError ? "No hay conexión con el servidor. Inicie el backend e intente de nuevo." : e.message;
  } finally {
    cargando.value = false;
  }
}
</script>

<template>
  <div class="login">
    <form class="card sheet" @submit.prevent="entrar" novalidate>
      <p class="brand num">{{ RESTAURANTE }}</p>
      <h1>Iniciar sesión</h1>
      <p class="muted">Plan de cocina · Pamplona</p>

      <label class="field">
        <span>Correo</span>
        <input v-model="correo" class="input" type="email" autocomplete="username" required autofocus />
      </label>
      <label class="field">
        <span>Contraseña</span>
        <input v-model="clave" class="input" type="password" autocomplete="current-password" required />
      </label>

      <p v-if="error" class="error" role="alert">{{ error }}</p>

      <button class="btn btn--primary" type="submit" :disabled="cargando || !correo || !clave">
        <LogIn :size="18" aria-hidden="true" /> {{ cargando ? "Entrando…" : "Entrar" }}
      </button>
      <p class="muted small">Datos de demostración. Si no tiene cuenta, pídasela al administrador.</p>
    </form>
  </div>
</template>

<style scoped>
.login { min-height: 100vh; display: grid; place-items: center; padding: var(--s-5); background: var(--band); }
.card { width: min(420px, 100%); padding: var(--s-6); display: grid; gap: var(--s-4); }
.brand { font-size: 1.6rem; text-transform: uppercase; letter-spacing: 0.02em; color: var(--band); line-height: 1; }
h1 { font-size: var(--t-2xl); }
.error { color: var(--festivo); background: var(--festivo-tint); padding: var(--s-2) var(--s-3); border-radius: var(--r-sm); font-weight: 700; }
.small { font-size: var(--t-sm); }
.btn { justify-content: center; }
</style>
