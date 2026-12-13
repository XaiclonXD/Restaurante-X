// Lectura del CSV de ventas en el navegador (sin dependencias).
// Columnas esperadas: fecha, plato, unidades. Separador ; o , (se detecta en la cabecera).

const sinTildes = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();

/** Divide una línea respetando comillas dobles. */
function dividir(linea, sep) {
  const out = []; let cur = ""; let q = false;
  for (let i = 0; i < linea.length; i++) {
    const c = linea[i];
    if (q) {
      if (c === '"' && linea[i + 1] === '"') { cur += '"'; i++; }
      else if (c === '"') q = false;
      else cur += c;
    } else if (c === '"') q = true;
    else if (c === sep) { out.push(cur); cur = ""; }
    else cur += c;
  }
  out.push(cur);
  return out.map((x) => x.trim());
}

/** "2026-11-23" o "23/11/2026" → ISO, o null si no es una fecha real. */
function leerFecha(txt) {
  let y, m, d;
  let r = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(txt);
  if (r) [, y, m, d] = r.map(Number);
  else if ((r = /^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$/.exec(txt))) [, d, m, y] = r.map(Number);
  else return null;
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) return null;
  return dt.toISOString().slice(0, 10);
}

/**
 * @param {string} texto contenido del archivo
 * @param {Array<{id:string,nombre:string}>} platos
 * @returns {{ fatal?: string, sep?: string, filas: Array }}
 * Cada fila: { linea, fecha, platoTxt, platoId, unidades, errores: string[] }
 */
export function leerVentas(texto, platos) {
  const lineas = texto.replace(/^﻿/, "").split(/\r?\n/);
  const iCab = lineas.findIndex((l) => l.trim() !== "");
  if (iCab < 0) return { fatal: "El archivo está vacío.", filas: [] };
  const cab = lineas[iCab];
  const sep = (cab.match(/;/g) || []).length >= (cab.match(/,/g) || []).length ? ";" : ",";
  const cols = dividir(cab, sep).map(sinTildes);
  const idx = { fecha: cols.indexOf("fecha"), plato: cols.indexOf("plato"), unidades: cols.indexOf("unidades") };
  const faltan = Object.entries(idx).filter(([, i]) => i < 0).map(([k]) => k);
  if (faltan.length) {
    return { fatal: `La primera fila debe tener las columnas fecha, plato y unidades. Falta: ${faltan.join(", ")}.`, filas: [] };
  }

  const porNombre = new Map();
  for (const p of platos) { porNombre.set(sinTildes(p.id), p.id); porNombre.set(sinTildes(p.nombre), p.id); }

  const filas = [];
  for (let i = iCab + 1; i < lineas.length; i++) {
    if (lineas[i].trim() === "") continue;
    const c = dividir(lineas[i], sep);
    const errores = [];
    const fechaTxt = c[idx.fecha] ?? "";
    const platoTxt = c[idx.plato] ?? "";
    const uniTxt = c[idx.unidades] ?? "";
    const fecha = leerFecha(fechaTxt);
    if (!fechaTxt) errores.push("falta la fecha");
    else if (!fecha) errores.push(`fecha no válida «${fechaTxt}» (use AAAA-MM-DD o DD/MM/AAAA)`);
    if (!platoTxt) errores.push("falta el plato");
    const unidades = /^\d+$/.test(uniTxt) ? Number(uniTxt) : null;
    if (!uniTxt) errores.push("faltan las unidades");
    else if (unidades === null) errores.push(`unidades no válidas «${uniTxt}» (número entero, sin decimales)`);
    filas.push({
      linea: i + 1, fecha, fechaTxt, platoTxt, unidades, errores,
      platoId: platoTxt ? porNombre.get(sinTildes(platoTxt)) || null : null,
      clave: sinTildes(platoTxt),
    });
  }
  if (!filas.length) return { fatal: "El archivo solo tiene la fila de títulos; no trae ventas.", filas: [] };
  return { sep, filas };
}

/** Plantilla de ejemplo con el separador ; (el que usa Excel en Colombia). */
export function plantilla(platos, fechas) {
  const filas = ["fecha;plato;unidades"];
  const ejemplo = platos.slice(0, 3);
  fechas.forEach((f, j) => ejemplo.forEach((p, i) => filas.push(`${f};${p.nombre};${[58, 31, 16][i] + j * 3}`)));
  return "﻿" + filas.join("\r\n") + "\r\n";
}
