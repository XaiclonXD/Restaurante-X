<script setup>
// Asistente de cocina: conversa en lenguaje natural sobre el plan, las compras y las ventas.
// Corre con un modelo local (Ollama). Las cifras las traen herramientas que consultan el modelo y la base
// de datos; el asistente no escribe nada. Si Ollama no está disponible, solo esta pantalla lo avisa.
import { nextTick, onMounted, ref } from "vue";
import { Bot, Send, WifiOff, Wrench } from "lucide-vue-next";
import { estadoAsistente, historialAsistente, preguntarAsistente } from "../data/api.js";

const SUGERENCIAS = [
  "¿Cuántas porciones debo preparar mañana?",
  "¿Qué insumos compro para mañana?",
  "¿Qué tan preciso es el modelo?",
  "¿Cómo se calcula la lista de compras?",
];
const NOMBRE_HERRAMIENTA = {
  plan_del_dia: "plan del día", lista_de_compras: "lista de compras", ventas_recientes: "ventas recientes",
  informacion_del_modelo: "información del modelo", buscar_en_documentos: "manual y recetas",
};

const estado = ref(null);       // { disponible, modelo, motivo } | "error"
const mensajes = ref([]);       // { rol: "usuario" | "asistente", texto, herramientas? , error? }
const texto = ref("");
const pensando = ref(false);
const lista = ref(null);

const bajar = () => nextTick(() => lista.value?.scrollTo({ top: lista.value.scrollHeight }));

onMounted(async () => {
  try { estado.value = await estadoAsistente(); } catch { estado.value = "error"; }
  try { mensajes.value = await historialAsistente(); } catch { /* sin historial: conversación nueva */ }
  bajar();
});

async function enviar(t = texto.value) {
  t = t.trim();
  if (!t || pensando.value) return;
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
  }
}
</script>

<template>
  <section class="asi" aria-labelledby="t-asi">
    <header class="asi__head">
      <h1 id="t-asi" class="num"><Bot :size="26" aria-hidden="true" /> Asistente</h1>
      <p v-if="estado?.disponible" class="asi__meta">Modelo local: {{ estado.modelo }}. No guarda nada en el sistema: solo consulta.</p>
    </header>

    <p v-if="estado && !estado.disponible" class="asi__off" role="status">
      <WifiOff :size="20" aria-hidden="true" />
      <span>
        <strong>El asistente no está disponible.</strong>
        {{ estado === "error" ? "No hay conexión con el servidor." : estado.motivo }}
        El plan, las compras y los indicadores siguen funcionando.
      </span>
    </p>

    <div ref="lista" class="asi__chat" aria-live="polite" aria-label="Conversación">
      <div v-if="!mensajes.length" class="asi__vacio">
        <p>Pregunta por el plan, las compras, las ventas o cómo funciona el sistema.</p>
        <div class="asi__sug">
          <button v-for="s in SUGERENCIAS" :key="s" type="button" class="btn btn--small" :disabled="!estado?.disponible" @click="enviar(s)">{{ s }}</button>
        </div>
      </div>
      <article v-for="(m, i) in mensajes" :key="i" class="msg" :class="[`msg--${m.rol}`, { 'msg--error': m.error }]">
        <p class="msg__texto">{{ m.texto }}</p>
        <p v-if="m.herramientas?.length" class="msg__fuente">
          <Wrench :size="13" aria-hidden="true" /> Consultó: {{ [...new Set(m.herramientas)].map((h) => NOMBRE_HERRAMIENTA[h] || h).join(", ") }}
        </p>
      </article>
      <p v-if="pensando" class="msg msg--asistente msg--espera" role="status">Consultando…</p>
    </div>

    <form class="asi__form" @submit.prevent="enviar()">
      <label class="sr" for="pregunta">Tu pregunta</label>
      <input id="pregunta" v-model="texto" type="text" maxlength="1000" autocomplete="off"
        placeholder="Escribe tu pregunta…" :disabled="pensando || !estado?.disponible" />
      <button class="btn btn--primary" type="submit" :disabled="pensando || !texto.trim() || !estado?.disponible">
        <Send :size="16" aria-hidden="true" /> Enviar
      </button>
    </form>
    <p class="asi__aviso">Es un modelo pequeño que corre en este equipo: las cifras salen del sistema, pero la redacción puede fallar. Ante la duda, mira el plan del día.</p>
  </section>
</template>

<style scoped>
.asi { max-width: 860px; margin: 0 auto; display: grid; gap: var(--s-4); }
.asi__head h1 { display: flex; align-items: center; gap: var(--s-2); font-size: 2rem; text-transform: uppercase; }
.asi__meta { color: var(--ink-2); font-size: var(--t-sm); }
.asi__off { display: flex; gap: var(--s-3); padding: var(--s-3) var(--s-4); background: var(--warn-tint); border: 1px solid var(--warn); border-radius: var(--r-md); }
.asi__chat { background: var(--sheet); border: 1px solid var(--rule); border-radius: var(--r-md); padding: var(--s-4);
  height: min(58vh, 560px); overflow-y: auto; display: flex; flex-direction: column; gap: var(--s-3); }
.asi__vacio { margin: auto; text-align: center; display: grid; gap: var(--s-3); color: var(--ink-2); }
.asi__sug { display: flex; flex-wrap: wrap; gap: var(--s-2); justify-content: center; }
.msg { max-width: 85%; padding: var(--s-3) var(--s-4); border-radius: var(--r-md); line-height: 1.45; }
.msg__texto { white-space: pre-wrap; overflow-wrap: anywhere; }
.msg--usuario { align-self: flex-end; background: var(--band); color: var(--band-ink); }
.msg--asistente { align-self: flex-start; background: var(--sheet-2); border: 1px solid var(--rule); }
.msg--error { background: var(--warn-tint); border-color: var(--warn); }
.msg--espera { color: var(--ink-2); font-style: italic; }
.msg__fuente { display: flex; align-items: center; gap: 6px; margin-top: var(--s-2); font-size: var(--t-xs); color: var(--ink-2); }
.asi__form { display: flex; gap: var(--s-2); }
.asi__form input { flex: 1; min-height: 44px; padding: 0 var(--s-3); border: 1px solid var(--rule-strong); border-radius: var(--r-md); font: inherit; background: var(--sheet); }
.asi__aviso { font-size: var(--t-xs); color: var(--ink-2); }
.sr { position: absolute; left: -999px; }
</style>
