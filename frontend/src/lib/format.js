import { parse } from "../data/demo.js";

const DIAS = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];
const DIAS_CORTOS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"];
const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];

export const nombreDia = (iso) => DIAS[parse(iso).getUTCDay()];
export const diaCorto = (wd) => DIAS_CORTOS[wd];
export const numeroDia = (iso) => parse(iso).getUTCDate();
export const nombreMes = (iso) => MESES[parse(iso).getUTCMonth()];
export const anio = (iso) => parse(iso).getUTCFullYear();
/** "lunes 30 de noviembre" */
export const fechaLarga = (iso) => `${nombreDia(iso)} ${numeroDia(iso)} de ${nombreMes(iso)}`;
/** "30 nov" */
export const fechaCorta = (iso) => `${numeroDia(iso)} ${nombreMes(iso).slice(0, 3)}`;

const nf = new Intl.NumberFormat("es-CO");
const nf1 = new Intl.NumberFormat("es-CO", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
export const n = (x) => nf.format(x);
export const n1 = (x) => nf1.format(x);
/** 0.169 → "16,9 %" */
export const pct = (x, dec = 1) => `${new Intl.NumberFormat("es-CO", { minimumFractionDigits: dec, maximumFractionDigits: dec }).format(x * 100)} %`;
/** factor 0.12 → "+12 %" */
export const signedPct = (x) => `${x > 0 ? "+" : "−"}${Math.round(Math.abs(x) * 100)} %`;
export const cop = (x) => new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 }).format(x);
/** cantidades de insumos: 2 decimales para kg, enteros para unidades */
export const cantidad = (x, unidad) => (unidad === "kg" ? `${nf1.format(Math.ceil(x * 10) / 10)} kg` : `${nf.format(Math.ceil(x))} und`);
