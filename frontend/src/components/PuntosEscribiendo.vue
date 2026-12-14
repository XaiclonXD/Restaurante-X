<script setup>
// Tres puntos que rebotan mientras el asistente consulta. Se detiene solo al desaparecer.
import { onBeforeUnmount, onMounted, ref } from "vue";
import { animate, stagger } from "animejs";

const punto = ref(null);
let anim = null;
onMounted(() => {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  anim = animate(punto.value.children, {
    translateY: [0, -5], opacity: [0.35, 1], duration: 380, ease: "inOutSine",
    loop: true, alternate: true, delay: stagger(130),
  });
});
onBeforeUnmount(() => anim?.cancel());
</script>

<template>
  <span ref="punto" class="pts" aria-hidden="true"><i /><i /><i /></span>
</template>

<style scoped>
.pts { display: inline-flex; gap: 5px; align-items: center; height: 14px; }
.pts i { width: 7px; height: 7px; border-radius: 50%; background: var(--ink-2); display: block; opacity: 0.6; }
</style>
