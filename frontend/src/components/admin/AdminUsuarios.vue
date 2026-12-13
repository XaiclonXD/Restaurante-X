<script setup>
import { onMounted, reactive, ref } from "vue";
import { Check, Minus, UserPlus } from "lucide-vue-next";
import { listarUsuarios, crearUsuario } from "../../data/api.js";

const ROL = { administrador: "Administrador", jefe_cocina: "Jefe de cocina" };
const usuarios = ref([]);
const cargando = ref(true);
const aviso = ref("");
const error = ref("");
const form = reactive({ nombre: "", correo: "", rol: "jefe_cocina", clave: "" });

async function cargar() {
  try { usuarios.value = await listarUsuarios(); } catch (e) { error.value = e.message; } finally { cargando.value = false; }
}
async function crear() {
  error.value = aviso.value = "";
  try {
    const u = await crearUsuario({ ...form });
    usuarios.value.push(u);
    aviso.value = `Usuario ${u.correo} creado.`;
    Object.assign(form, { nombre: "", correo: "", rol: "jefe_cocina", clave: "" });
  } catch (e) { error.value = e.message; }
}
onMounted(cargar);

const PANTALLAS = [
  { nombre: "Plan del día", admin: true, cocina: true, nota: "Ver y ajustar porciones" },
  { nombre: "Lista de compras", admin: true, cocina: true, nota: "" },
  { nombre: "Cierre del día", admin: true, cocina: true, nota: "Registrar preparadas, desechadas y agotados" },
  { nombre: "Indicadores", admin: true, cocina: false, nota: "Desperdicio, agotados y error del modelo" },
  { nombre: "Administración", admin: true, cocina: false, nota: "Platos, recetas, ventas, calendario, usuarios" },
];
</script>

<template>
  <div class="us">
    <p class="intro">Hay dos roles. El jefe de cocina ve lo necesario para cocinar y cerrar el día; el administrador ve todo.</p>

    <div class="scroll">
      <table class="table">
        <caption class="sr-only">Usuarios del sistema</caption>
        <thead>
          <tr><th scope="col">Usuario</th><th scope="col">Rol</th><th scope="col">Correo</th></tr>
        </thead>
        <tbody>
          <tr v-for="u in usuarios" :key="u.id">
            <th scope="row" class="name">{{ u.nombre }}</th>
            <td>{{ ROL[u.rol] }}</td>
            <td class="muted">{{ u.correo }}</td>
          </tr>
          <tr v-if="!cargando && !usuarios.length"><td colspan="3" class="muted">No hay usuarios.</td></tr>
        </tbody>
      </table>
    </div>

    <form class="nuevo" @submit.prevent="crear" novalidate>
      <h3 class="sub">Crear usuario</h3>
      <div class="grid">
        <label class="field"><span>Nombre</span><input v-model="form.nombre" class="input" required minlength="2" /></label>
        <label class="field"><span>Correo</span><input v-model="form.correo" class="input" type="email" required /></label>
        <label class="field"><span>Rol</span>
          <select v-model="form.rol" class="input"><option value="jefe_cocina">Jefe de cocina</option><option value="administrador">Administrador</option></select>
        </label>
        <label class="field"><span>Contraseña (mínimo 8)</span><input v-model="form.clave" class="input" type="password" minlength="8" autocomplete="new-password" required /></label>
      </div>
      <p v-if="error" class="msg msg--err" role="alert">{{ error }}</p>
      <p v-if="aviso" class="msg msg--ok" role="status">{{ aviso }}</p>
      <button type="submit" class="btn btn--primary" :disabled="!form.nombre || !form.correo || form.clave.length < 8"><UserPlus :size="18" aria-hidden="true" /> Crear usuario</button>
    </form>

    <section aria-labelledby="perm-t" class="perm">
      <h3 id="perm-t" class="sub">Qué ve cada rol</h3>
      <div class="scroll">
        <table class="table">
          <thead>
            <tr>
              <th scope="col">Pantalla</th>
              <th scope="col">Administrador</th>
              <th scope="col">Jefe de cocina</th>
              <th scope="col">Para qué</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in PANTALLAS" :key="p.nombre">
              <th scope="row" class="name">{{ p.nombre }}</th>
              <td v-for="(r, i) in [p.admin, p.cocina]" :key="i">
                <span class="yn" :class="r ? 'yn--y' : 'yn--n'">
                  <component :is="r ? Check : Minus" :size="18" aria-hidden="true" />
                  {{ r ? "Sí" : "No" }}
                </span>
              </td>
              <td class="muted">{{ p.nota }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.us { display: grid; gap: var(--s-5); }
.intro { max-width: 70ch; color: var(--ink-2); }
.scroll { overflow-x: auto; }
.name { text-align: left; font-weight: 700; padding: var(--s-3); border-bottom: 1px solid var(--rule); }
.sub { font-size: var(--t-lg); text-transform: uppercase; letter-spacing: 0.04em; }
.perm { display: grid; gap: var(--s-3); }
.yn { display: inline-flex; align-items: center; gap: var(--s-1); font-weight: 700; }
.yn--y { color: var(--ok); }
.yn--n { color: var(--ink-3); }
.small { font-size: var(--t-sm); color: var(--ink-2); }
.nuevo { display: grid; gap: var(--s-3); max-width: 760px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: var(--s-3); }
.msg { padding: var(--s-2) var(--s-3); border-radius: var(--r-sm); font-weight: 700; }
.msg--err { color: var(--festivo); background: var(--festivo-tint); }
.msg--ok { color: var(--ok); background: var(--ok-tint); }
.nuevo .btn { justify-self: start; }
</style>
