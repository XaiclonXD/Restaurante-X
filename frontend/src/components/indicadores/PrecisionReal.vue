<script setup>
// Qué tan bien acertó el modelo en días que YA pasaron: pronóstico guardado frente a la venta real (datos de la base).
// Es la evaluación honesta: el modelo no había visto esas ventas cuando las predijo.
import { computed, onMounted, ref } from "vue";
import { WifiOff } from "lucide-vue-next";
import { modeloVsRealidad } from "../../data/api.js";
import { pct } from "../../lib/format.js";

const estado = ref("cargando");   // cargando | listo | vacio | error
const d = ref(null);
const DIA = new Intl.DateTimeFormat("es-CO", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
const fmt = (iso) => DIA.format(new Date(`${iso}T00:00:00Z`));

onMounted(async () => {
  try {
    d.value = await modeloVsRealidad();
    estado.value = d.value.dias.length ? "listo" : "vacio";
  } catch { estado.value = "error"; }
});

const max = computed(() => Math.max(1, ...(d.value?.dias || []).flatMap((x) => [x.real, x.predicho])));
const mejora = computed(() => {
  const m = d.value?.wape_modelo, i = d.value?.wape_ingenuo;
  return m != null && i ? Math.round((1 - m / i) * 100) : null;
});
</script>

<template>
  <section class="sheet pr" aria-labelledby="t-pr">
    <div class="pr__head">
      <h2 id="t-pr">Qué tan bien acertó el modelo</h2>
      <span class="demo">Ventas de demostración</span>
    </div>
    <p v-if="estado === 'cargando'" class="pr__msg" role="status">Calculando…</p>
    <p v-else-if="estado === 'error'" class="pr__msg pr__msg--off" role="status"><WifiOff :size="16" aria-hidden="true" /> No se pudo consultar el servidor.</p>
    <p v-else-if="estado === 'vacio'" class="pr__msg">Todavía no hay días con pronóstico guardado y venta real para comparar.</p>
    <template v-else>
      <p class="pr__sub">
        En los <strong>{{ d.dias.length }} días</strong> que ya pasaron y tenían pronóstico guardado, el modelo se equivocó
        <strong>{{ pct(d.wape_modelo, 1) }}</strong>
        <template v-if="d.wape_ingenuo != null"> y repetir la venta de la semana anterior, <strong>{{ pct(d.wape_ingenuo, 1) }}</strong>
          <template v-if="mejora !== null && mejora > 0"> ({{ mejora }} % mejor)</template><template v-else-if="mejora !== null"> (el modelo no superó al método ingenuo)</template></template>.
      </p>
      <div class="pr__chart" role="img" :aria-label="`Venta real y pronóstico de ${d.dias.length} días`">
        <div v-for="x in d.dias" :key="x.fecha" class="pr__dia">
          <div class="pr__bars">
            <span class="pr__bar pr__bar--real" :style="{ height: `${(x.real / max) * 100}%` }" :title="`Real: ${x.real}`"></span>
            <span class="pr__bar pr__bar--pred" :style="{ height: `${(x.predicho / max) * 100}%` }" :title="`Pronóstico: ${x.predicho}`"></span>
          </div>
          <span class="pr__nums num">{{ x.real }}<small>/{{ x.predicho }}</small></span>
          <span class="pr__wape" :class="{ 'is-bad': x.wape != null && x.wape > 0.25 }">{{ x.wape == null ? "–" : pct(x.wape, 0) }}</span>
          <span class="pr__fecha">{{ fmt(x.fecha) }}</span>
        </div>
      </div>
      <ul class="pr__leyenda" aria-label="Convenciones">
        <li><i class="sw sw--real"></i> Venta real</li>
        <li><i class="sw sw--pred"></i> Pronóstico del modelo</li>
        <li>Debajo: <em>real/pronóstico</em> y el error del día</li>
      </ul>
    </template>
  </section>
</template>

<style scoped>
.pr { padding: var(--s-5); }
.pr__head { display: flex; align-items: center; gap: var(--s-3); flex-wrap: wrap; }
.pr__head h2 { font-size: 1.5rem; text-transform: uppercase; }
.demo { font-family: var(--f-display); font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; font-size: var(--t-xs); padding: 2px 8px; border: 2px solid #c25b6b; color: #9a2f41; border-radius: var(--r-sm); }
.pr__sub, .pr__msg { margin: var(--s-3) 0; color: var(--ink-2); }
.pr__msg--off { display: flex; align-items: center; gap: var(--s-2); color: var(--warn); }
.pr__chart { display: flex; gap: var(--s-2); overflow-x: auto; padding-bottom: var(--s-2); }
.pr__dia { flex: 1 0 64px; display: flex; flex-direction: column; align-items: center; gap: 2px; }
.pr__bars { height: 120px; display: flex; align-items: flex-end; gap: 4px; }
.pr__bar { width: 18px; border-radius: 2px 2px 0 0; min-height: 2px; }
.pr__bar--real { background: var(--ink); }
.pr__bar--pred { background: var(--band); opacity: 0.6; }
.pr__nums { font-size: var(--t-sm); font-weight: 700; }
.pr__nums small { font-weight: 400; color: var(--ink-2); }
.pr__wape { font-size: var(--t-xs); font-weight: 700; color: var(--ok); }
.pr__wape.is-bad { color: var(--warn); }
.pr__fecha { font-size: var(--t-xs); color: var(--ink-2); text-align: center; }
.pr__leyenda { display: flex; flex-wrap: wrap; gap: var(--s-4); list-style: none; padding: 0; margin: var(--s-2) 0 0; font-size: var(--t-xs); color: var(--ink-2); }
.sw { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 4px; }
.sw--real { background: var(--ink); } .sw--pred { background: var(--band); opacity: 0.6; }
</style>
