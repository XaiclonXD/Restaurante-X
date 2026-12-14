<script setup>
// Minichat del asistente: botón fijo abajo a la derecha que despliega y pliega el panel.
// Vive en App.vue, así que la conversación sigue abierta al cambiar de pantalla.
// Usa un modelo local (Ollama); las cifras las traen herramientas de solo lectura, no escribe nada.
import { nextTick, ref, watch } from "vue";
import { Bot, Send, WifiOff, Wrench, X } from "lucide-vue-next";
import { estadoAsistente, historialAsistente, preguntarAsistente } from "../data/api.js";

const SUGERENCIAS = [
  "¿Cuántas porciones debo preparar mañana?",
  "¿Qué insumos compro para mañana?",
  "¿Qué tan preciso es el modelo?",
];
const NOMBRE_HERRAMIENTA = {
  plan_del_dia: "plan del día", lista_de_compras: "lista de compras", ventas_recientes: "ventas recientes",
  informacion_del_modelo: "información del modelo", buscar_en_documentos: "manual y recetas",
};

const abierto = ref(false);
const estado = ref(null);       // { disponible, modelo, motivo } | "error"
const mensajes = ref([]);       // { rol, texto, herramientas?, error? }
const texto = ref("");
const pensando = ref(false);
const lista = ref(null);
const entrada = ref(null);
let cargado = false;

const bajar = () => nextTick(() => lista.value?.scrollTo({ top: lista.value.scrollHeight }));

// El estado y el historial se piden la primera vez que se abre, no al cargar la app.
watch(abierto, async (v) => {
  if (!v) return;
  nextTick(() => entrada.value?.focus());
  if (cargado) return bajar();
  cargado = true;
  try { estado.value = await estadoAsistente(); } catch { estado.value = "error"; }
  try { mensajes.value = await historialAsistente(); } catch { /* conversación nueva */ }
  bajar();
});

async function enviar(t = texto.value) {
  t = t.trim();
  if (!t || pensando.value || !estado.value?.disponible) return;
  texto.value = "";
  mensajes.value.push({ rol: "usuario", texto: t });
  pensando.value = true;
  bajar();
  try {
    const r = await preguntarAsistente(t);
    mensajes.value.push({ rol: "asistente", texto: r.respuesta, herramientas: r.herramientas });
  } catch (e) {
    mensajes.value.push({ rol: "asistente", texto: e.message, error: true });
  } finally {
    pensando.value = false;
    bajar();
    nextTick(() => entrada.value?.focus());
  }
}
</script>

<template>
  <div class="mini" @keydown.esc="abierto = false">
    <Transition name="panel">
      <section v-if="abierto" id="panel-asistente" class="mini__panel" role="dialog" aria-label="Asistente de cocina">
        <header class="mini__head">
          <Bot :size="20" aria-hidden="true" />
          <div>
            <p class="mini__titulo">Asistente</p>
            <p v-if="estado?.disponible" class="mini__meta">Modelo local · solo consulta</p>
          </div>
          <button type="button" class="mini__x" aria-label="Plegar el asistente" @click="abierto = false"><X :size="18" aria-hidden="true" /></button>
        </header>

        <p v-if="estado && !estado.disponible" class="mini__off" role="status">
          <WifiOff :size="18" aria-hidden="true" />
          <span><strong>No disponible.</strong> {{ estado === "error" ? "No hay conexión con el servidor." : estado.motivo }} El resto de la app sigue funcionando.</span>
        </p>

        <div ref="lista" class="mini__chat" aria-live="polite" aria-label="Conversación">
          <div v-if="!mensajes.length && estado?.disponible" class="mini__vacio">
            <p>Pregunta por el plan, las compras, las ventas o cómo funciona el sistema.</p>
            <button v-for="s in SUGERENCIAS" :key="s" type="button" class="btn btn--small" @click="enviar(s)">{{ s }}</button>
          </div>
          <article v-for="(m, i) in mensajes" :key="i" class="msg" :class="[`msg--${m.rol}`, { 'msg--error': m.error }]">
            <p class="msg__texto">{{ m.texto }}</p>
            <p v-if="m.herramientas?.length" class="msg__fuente">
              <Wrench :size="12" aria-hidden="true" /> Consultó: {{ [...new Set(m.herramientas)].map((h) => NOMBRE_HERRAMIENTA[h] || h).join(", ") }}
            </p>
          </article>
          <p v-if="pensando" class="msg msg--asistente msg--espera" role="status">Consultando…</p>
        </div>

        <form class="mini__form" @submit.prevent="enviar()">
          <label class="sr" for="pregunta-asistente">Tu pregunta</label>
          <input id="pregunta-asistente" ref="entrada" v-model="texto" type="text" maxlength="1000" autocomplete="off"
            placeholder="Escribe tu pregunta…" :disabled="pensando || !estado?.disponible" />
          <button class="btn btn--primary btn--small" type="submit" :disabled="pensando || !texto.trim() || !estado?.disponible" aria-label="Enviar">
            <Send :size="16" aria-hidden="true" />
          </button>
        </form>
        <p class="mini__aviso">Modelo pequeño: las cifras salen del sistema, pero la redacción puede fallar.</p>
      </section>
    </Transition>

    <button type="button" class="mini__fab" :class="{ 'is-open': abierto }" :aria-expanded="abierto" aria-controls="panel-asistente"
      @click="abierto = !abierto">
      <Bot :size="22" aria-hidden="true" />
      <span>{{ abierto ? "Plegar" : "Asistente" }}</span>
    </button>
  </div>
</template>

<style scoped>
.mini { position: fixed; right: var(--s-5); bottom: var(--s-5); z-index: 50; display: flex; flex-direction: column; align-items: flex-end; gap: var(--s-3); }
.mini__fab { display: inline-flex; align-items: center; gap: 8px; min-height: 48px; padding: 0 var(--s-4); border-radius: 999px; cursor: pointer;
  background: var(--band); color: var(--band-ink); border: 2px solid var(--band-deep); box-shadow: 0 4px 14px rgba(20, 23, 28, 0.28);
  font-family: var(--f-display); font-weight: 700; font-size: 1.05rem; text-transform: uppercase; letter-spacing: 0.05em;
  transition: transform 160ms var(--ease-out), background 160ms var(--ease-out); }
.mini__fab:hover { background: var(--band-deep); }
.mini__fab:active { transform: scale(0.97); }
.mini__fab:focus-visible { outline: 3px solid var(--ink); outline-offset: 2px; }
.mini__panel { width: min(390px, calc(100vw - 32px)); height: min(560px, calc(100vh - 140px)); display: flex; flex-direction: column;
  background: var(--sheet); border: 2px solid var(--rule-strong); border-radius: var(--r-md); box-shadow: 0 10px 30px rgba(20, 23, 28, 0.3); overflow: hidden; }
.mini__head { display: flex; align-items: center; gap: var(--s-2); padding: var(--s-3) var(--s-4); background: var(--band); color: var(--band-ink); }
.mini__head > div { flex: 1; line-height: 1.15; }
.mini__titulo { font-family: var(--f-display); font-weight: 700; font-size: 1.15rem; text-transform: uppercase; letter-spacing: 0.04em; }
.mini__meta { font-size: var(--t-xs); color: var(--band-ink-2); }
.mini__x { display: grid; place-items: center; width: 32px; height: 32px; border-radius: var(--r-sm); border: 0; background: transparent; color: inherit; cursor: pointer; }
.mini__x:hover { background: rgba(255, 255, 255, 0.15); }
.mini__x:focus-visible { outline: 2px solid var(--band-ink); }
.mini__off { display: flex; gap: var(--s-2); margin: var(--s-3); padding: var(--s-2) var(--s-3); background: var(--warn-tint); border: 1px solid var(--warn); border-radius: var(--r-md); font-size: var(--t-sm); }
.mini__chat { flex: 1; overflow-y: auto; padding: var(--s-3); display: flex; flex-direction: column; gap: var(--s-2); background: var(--sheet-2); }
.mini__vacio { margin: auto 0; display: grid; gap: var(--s-2); color: var(--ink-2); font-size: var(--t-sm); }
.mini__vacio .btn { justify-content: flex-start; text-align: left; height: auto; padding: var(--s-2) var(--s-3); }
.msg { max-width: 90%; padding: var(--s-2) var(--s-3); border-radius: var(--r-md); line-height: 1.4; font-size: var(--t-sm); }
.msg__texto { white-space: pre-wrap; overflow-wrap: anywhere; }
.msg--usuario { align-self: flex-end; background: var(--band); color: var(--band-ink); }
.msg--asistente { align-self: flex-start; background: var(--sheet); border: 1px solid var(--rule); }
.msg--error { background: var(--warn-tint); border-color: var(--warn); }
.msg--espera { color: var(--ink-2); font-style: italic; }
.msg__fuente { display: flex; align-items: center; gap: 5px; margin-top: 6px; font-size: var(--t-xs); color: var(--ink-2); }
.mini__form { display: flex; gap: var(--s-2); padding: var(--s-3); border-top: 1px solid var(--rule); }
.mini__form input { flex: 1; min-width: 0; min-height: 40px; padding: 0 var(--s-3); border: 1px solid var(--rule-strong); border-radius: var(--r-md); font: inherit; background: var(--sheet); }
.mini__aviso { padding: 0 var(--s-3) var(--s-2); font-size: var(--t-xs); color: var(--ink-2); }
.sr { position: absolute; left: -999px; }
.panel-enter-active, .panel-leave-active { transition: opacity 160ms var(--ease-out), transform 160ms var(--ease-out); transform-origin: bottom right; }
.panel-enter-from, .panel-leave-to { opacity: 0; transform: translateY(8px) scale(0.97); }
@media (prefers-reduced-motion: reduce) { .panel-enter-active, .panel-leave-active, .mini__fab { transition: none; } }
@media print { .mini { display: none; } }
</style>
