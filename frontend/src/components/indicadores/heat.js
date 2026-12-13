// Escala de calor del desperdicio (% de porciones preparadas que se desecharon).
// Pasos fijos para que octubre y noviembre se lean con la misma regla.
export const PASOS = [
  { hasta: 0.08, etiqueta: "menos de 8 %" },
  { hasta: 0.11, etiqueta: "8 a 11 %" },
  { hasta: 0.14, etiqueta: "11 a 14 %" },
  { hasta: 0.17, etiqueta: "14 a 17 %" },
  { hasta: Infinity, etiqueta: "17 % o más" },
];

/** 0.123 → 2 (índice de --heat-*) */
export const paso = (desperdicio) => PASOS.findIndex((p) => desperdicio < p.hasta);
