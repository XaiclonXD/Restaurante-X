<script setup>
// Minichat del asistente: botón fijo abajo a la derecha que despliega y pliega el panel.
// Vive en App.vue, así que la conversación sigue abierta al cambiar de pantalla.
// Usa un modelo local (Ollama); las cifras las traen herramientas de solo lectura, no escribe nada.
// Animaciones con anime.js (se desactivan con "reducir movimiento").
import { nextTick, onMounted, ref, watch } from "vue";
import { animate, stagger } from "animejs";
import { Bot, RotateCcw, Send, WifiOff, Wrench, X } from "lucide-vue-next";
import PuntosEscribiendo from "./PuntosEscribiendo.vue";
import { estadoAsistente, historialAsistente, preguntarAsistente, reiniciarAsistente } from "../data/api.js";

const SUGERENCIAS = [
  "¿Cuántas porciones debo preparar mañana?",
  "¿Qué insumos compro para mañana?",
  "¿Qué tan preciso es el modelo?",
];
const NOMBRE_HERRAMIENTA = {
  plan_del_dia: "plan del día", lista_de_compras: "lista de compras", ventas_recientes: "ventas recientes",
  informacion_del_modelo: "información del modelo", buscar_en_documentos: "manual y recetas",
};
const movimiento = () => !matchMedia("(prefers-reduced-motion: reduce)").matches;

const abierto = ref(false);
const estado = ref(null);       // { disponible, modelo, motivo } | "error"
const mensajes = ref([]);       // { id, rol, texto, herramientas?, error? }
const texto = ref("");
const pensando = ref(false);
const confirmando = ref(false); // ¿borrar la conversación?
const lista = ref(null);
const entrada = ref(null);
const fab = ref(null);
const iconoReiniciar = ref(null);
let cargado = false;
let cargandoHistorial = false;  // durante la carga inicial los mensajes entran escalonados
let seq = 0;
const nuevo = (m) => ({ id: ++seq, ...m });

onMounted(() => {
  if (movimiento()) animate(fab.value, { scale: [0.4, 1], opacity: [0, 1], duration: 600, delay: 400, ease: "outBack" });
});

const bajar = () => nextTick(() => lista.value?.scrollTo({ top: lista.value.scrollHeight, behavior: movimiento() ? "smooth" : "auto" }));

// El estado y el historial se piden la primera vez que se abre, no al cargar la app.
watch(abierto, async (v) => {
  if (!v) { confirmando.value = false; return; }
  nextTick(() => entrada.value?.focus());
  if (cargado) return bajar();
  cargado = true;
  try { estado.value = await estadoAsistente(); } catch { estado.value = "error"; }
  cargandoHistorial = true;
  try { mensajes.value = (await historialAsistente()).map(nuevo); } catch { /* conversación nueva */ }
  await nextTick();
  cargandoHistorial = false;
  bajar();
});

// ---------- animaciones (hooks de <Transition>) ----------
function panelEntra(el, hecho) {
  if (!movimiento()) return hecho();
  animate(el, { opacity: [0, 1], translateY: [18, 0], scale: [0.94, 1], duration: 320, ease: "outExpo", onComplete: hecho });
  animate(el.querySelectorAll(".mini__vacio .btn"), { opacity: [0, 1], translateY: [8, 0], duration: 360, delay: stagger(70, { start: 160 }), ease: "outQuad" });
}
function panelSale(el, hecho) {
  if (!movimiento()) return hecho();
  animate(el, { opacity: [1, 0], translateY: [0, 14], scale: [1, 0.96], duration: 200, ease: "inQuad", onComplete: hecho });
}
function mensajeEntra(el, hecho) {
  if (!movimiento()) return hecho();
  const i = cargandoHistorial ? Number(el.dataset.i || 0) : 0;
  const mio = el.classList.contains("msg--usuario");
  animate(el, {
    opacity: [0, 1], translateY: [10, 0], translateX: [mio ? 12 : -12, 0], scale: [0.96, 1],
    duration: 340, delay: Math.min(i, 8) * 45, ease: "outCubic", onComplete: hecho,
  });
}

async function enviar(t = texto.value) {
  t = t.trim();
  if (!t || pensando.value || !estado.value?.disponible) return;
  texto.value = "";
  mensajes.value.push(nuevo({ rol: "usuario", texto: t }));
  pensando.value = true;
  bajar();
  try {
    const r = await preguntarAsistente(t);
    mensajes.value.push(nuevo({ rol: "asistente", texto: r.respuesta, herramientas: r.herramientas }));
  } catch (e) {
    mensajes.value.push(nuevo({ rol: "asistente", texto: e.message, error: true }));
  } finally {
    pensando.value = false;
    bajar();
    nextTick(() => entrada.value?.focus());
  }
}

async function reiniciar() {
  confirmando.value = false;
  if (movimiento() && iconoReiniciar.value) animate(iconoReiniciar.value, { rotate: [0, -360], duration: 520, ease: "inOutBack" });
  try { await reiniciarAsistente(); mensajes.value = []; } catch (e) {
    mensajes.value.push(nuevo({ rol: "asistente", texto: e.message, error: true }));
  }
}
</script>

<template>
  <div class="mini" @keydown.esc="abierto = false">
    <Transition :css="false" @enter="panelEntra" @leave="panelSale">
      <section v-if="abierto" id="panel-asistente" class="mini__panel" role="dialog" aria-label="Asistente de cocina">
        <header class="mini__head">
          <Bot :size="20" aria-hidden="true" />
          <div>
            <p class="mini__titulo">Asistente</p>
            <p v-if="estado?.disponible" class="mini__meta">Modelo local · solo consulta</p>
          </div>
          <button v-if="mensajes.length" type="button" class="mini__x" aria-label="Empezar una conversación nueva" title="Conversación nueva" @click="confirmando = !confirmando">
            <span ref="iconoReiniciar" class="mini__ico"><RotateCcw :size="16" aria-hidden="true" /></span>
          </button>
          <button type="button" class="mini__x" aria-label="Plegar el asistente" @click="abierto = false"><X :size="18" aria-hidden="true" /></button>
        </header>

        <p v-if="confirmando" class="mini__confirma" role="alert">
          <span>¿Borrar esta conversación?</span>
          <button type="button" class="btn btn--small" @click="confirmando = false">No</button>
          <button type="button" class="btn btn--small btn--primary" @click="reiniciar">Sí, borrar</button>
        </p>

        <p v-if="estado && !estado.disponible" class="mini__off" role="status">
          <WifiOff :size="18" aria-hidden="true" />
          <span><strong>No disponible.</strong> {{ estado === "error" ? "No hay conexión con el servidor." : estado.motivo }} El resto de la app sigue funcionando.</span>
        </p>

        <div ref="lista" class="mini__chat" aria-live="polite" aria-label="Conversación">
          <div v-if="!mensajes.length && estado?.disponible" class="mini__vacio">
            <p>Pregunta por el plan, las compras, las ventas o cómo funciona el sistema.</p>
            <button v-for="s in SUGERENCIAS" :key="s" type="button" class="btn btn--small" @click="enviar(s)">{{ s }}</button>
          </div>
          <TransitionGroup tag="div" class="mini__lista" :css="false" @enter="mensajeEntra">
            <article v-for="(m, i) in mensajes" :key="m.id" :data-i="i" class="msg" :class="[`msg--${m.rol}`, { 'msg--error': m.error }]">
              <p class="msg__texto">{{ m.texto }}</p>
              <p v-if="m.herramientas?.length" class="msg__fuente">
                <Wrench :size="12" aria-hidden="true" /> Consultó: {{ [...new Set(m.herramientas)].map((h) => NOMBRE_HERRAMIENTA[h] || h).join(", ") }}
              </p>
            </article>
            <p v-if="pensando" key="espera" class="msg msg--asistente msg--espera" role="status">
              <PuntosEscribiendo /> <span class="sr">Consultando…</span>
            </p>
          </TransitionGroup>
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

    <button ref="fab" type="button" class="mini__fab" :aria-expanded="abierto" aria-controls="panel-asistente" @click="abierto = !abierto">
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
  background: var(--sheet); border: 2px solid var(--rule-strong); border-radius: var(--r-md); box-shadow: 0 10px 30px rgba(20, 23, 28, 0.3); overflow: hidden; transform-origin: bottom right; }
.mini__head { display: flex; align-items: center; gap: var(--s-2); padding: var(--s-3) var(--s-4); background: var(--band); color: var(--band-ink); }
.mini__head > div { flex: 1; line-height: 1.15; }
.mini__titulo { font-family: var(--f-display); font-weight: 700; font-size: 1.15rem; text-transform: uppercase; letter-spacing: 0.04em; }
.mini__meta { font-size: var(--t-xs); color: var(--band-ink-2); }
.mini__x { display: grid; place-items: center; width: 32px; height: 32px; border-radius: var(--r-sm); border: 0; background: transparent; color: inherit; cursor: pointer; }
.mini__x:hover { background: rgba(255, 255, 255, 0.15); }
.mini__x:focus-visible { outline: 2px solid var(--band-ink); }
.mini__ico { display: grid; place-items: center; }
.mini__confirma { display: flex; align-items: center; gap: var(--s-2); padding: var(--s-2) var(--s-3); background: var(--warn-tint); font-size: var(--t-sm); }
.mini__confirma span { flex: 1; }
.mini__off { display: flex; gap: var(--s-2); margin: var(--s-3); padding: var(--s-2) var(--s-3); background: var(--warn-tint); border: 1px solid var(--warn); border-radius: var(--r-md); font-size: var(--t-sm); }
.mini__chat { flex: 1; overflow-y: auto; padding: var(--s-3); background: var(--sheet-2); display: flex; flex-direction: column; }
.mini__lista { display: flex; flex-direction: column; gap: var(--s-2); }
.mini__vacio { margin: auto 0; display: grid; gap: var(--s-2); color: var(--ink-2); font-size: var(--t-sm); }
.mini__vacio .btn { justify-content: flex-start; text-align: left; height: auto; padding: var(--s-2) var(--s-3); }
.msg { max-width: 90%; padding: var(--s-2) var(--s-3); border-radius: var(--r-md); line-height: 1.4; font-size: var(--t-sm); }
.msg__texto { white-space: pre-wrap; overflow-wrap: anywhere; }
.msg--usuario { align-self: flex-end; background: var(--band); color: var(--band-ink); border-bottom-right-radius: 2px; }
.msg--asistente { align-self: flex-start; background: var(--sheet); border: 1px solid var(--rule); border-bottom-left-radius: 2px; }
.msg--error { background: var(--warn-tint); border-color: var(--warn); }
.msg--espera { padding: var(--s-3); }
.msg__fuente { display: flex; align-items: center; gap: 5px; margin-top: 6px; font-size: var(--t-xs); color: var(--ink-2); }
.mini__form { display: flex; gap: var(--s-2); padding: var(--s-3); border-top: 1px solid var(--rule); }
.mini__form input { flex: 1; min-width: 0; min-height: 40px; padding: 0 var(--s-3); border: 1px solid var(--rule-strong); border-radius: var(--r-md); font: inherit; background: var(--sheet); }
.mini__aviso { padding: 0 var(--s-3) var(--s-2); font-size: var(--t-xs); color: var(--ink-2); }
/* Oculto a la vista pero leído por lectores de pantalla (position:absolute con left negativo se escapaba del panel). */
.sr { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }
@media (prefers-reduced-motion: reduce) { .mini__fab { transition: none; } }
@media print { .mini { display: none; } }
</style>
