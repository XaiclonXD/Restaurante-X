// Conexión con el backend (FastAPI): sesión, usuarios y predicción.
// Si el modelo no responde, la interfaz sigue con los datos de demostración.
import { reactive } from "vue";
import { MODELO } from "./demo.js";
import { store } from "../store.js";

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const KEY = "restaurante-x-sesion"; // sessionStorage: se borra al cerrar la pestaña
const ROL_TEXTO = { administrador: "Administrador", jefe_cocina: "Jefe de cocina" };

export const sesion = reactive({ token: null, usuario: null });

function aplicarSesion(token, usuario) {
  sesion.token = token;
  sesion.usuario = usuario;
  store.rol = ROL_TEXTO[usuario.rol];
  try { sessionStorage.setItem(KEY, JSON.stringify({ token, usuario })); } catch { /* sin almacenamiento */ }
}

export function restaurarSesion() {
  try {
    const g = JSON.parse(sessionStorage.getItem(KEY));
    if (g?.token && g?.usuario) aplicarSesion(g.token, g.usuario);
  } catch { /* sesión corrupta: se ignora */ }
}

export function cerrarSesion() {
  sesion.token = null;
  sesion.usuario = null;
  MODELO.estado = "cargando"; MODELO.dias = {}; MODELO.clima = {}; MODELO.info = null;
  try { sessionStorage.removeItem(KEY); } catch { /* sin almacenamiento */ }
}

async function pedir(ruta, { metodo = "GET", cuerpo } = {}) {
  const r = await fetch(`${BASE}${ruta}`, {
    method: metodo,
    headers: { ...(cuerpo ? { "Content-Type": "application/json" } : {}), ...(sesion.token ? { Authorization: `Bearer ${sesion.token}` } : {}) },
    body: cuerpo ? JSON.stringify(cuerpo) : undefined,
  });
  if (r.status === 401 && sesion.token) cerrarSesion();
  if (!r.ok) {
    const d = await r.json().catch(() => ({}));
    const e = new Error(typeof d.detail === "string" ? d.detail : "No se pudo completar la solicitud.");
    e.status = r.status;
    throw e;
  }
  return r.status === 204 ? null : r.json();
}

export async function iniciarSesion(correo, clave) {
  const d = await pedir("/api/auth/login", { metodo: "POST", cuerpo: { correo, clave } });
  aplicarSesion(d.token, d.usuario);
}

export const listarUsuarios = () => pedir("/api/usuarios");
export const crearUsuario = (datos) => pedir("/api/usuarios", { metodo: "POST", cuerpo: datos });

export async function cargarModelo(desde) {
  try {
    const d = await pedir(`/api/plan/semana?desde=${desde}`);
    MODELO.dias = d.dias;
    MODELO.clima = d.clima;
    MODELO.info = d.info;
    MODELO.estado = "conectado";
  } catch {
    MODELO.estado = "sin-conexion";
  }
}

// Asistente (LLM local). Si Ollama no está corriendo, estadoAsistente() lo dice y el resto de la app sigue igual.
export const estadoAsistente = () => pedir("/api/asistente/estado");
export const historialAsistente = () => pedir("/api/asistente/historial");
export const preguntarAsistente = (texto) => pedir("/api/asistente/mensaje", { metodo: "POST", cuerpo: { texto } });
export const reiniciarAsistente = () => pedir("/api/asistente/reiniciar", { metodo: "POST" });

// Ventas ya ocurridas, cierre del día e indicadores con datos de la base.
export const ventasRango = (desde, hasta) => pedir(`/api/ventas${desde ? `?desde=${desde}&hasta=${hasta}` : ""}`);
export const cierresRango = (desde, hasta) => pedir(`/api/cierre?desde=${desde}&hasta=${hasta}`);
export const guardarCierreDia = (fecha, platos) => pedir("/api/cierre", { metodo: "POST", cuerpo: { fecha, platos } });
export const modeloVsRealidad = () => pedir("/api/indicadores/modelo");

/** Trae los cierres guardados en la base (últimos 90 días hasta `hasta`) y los deja en el estado de la interfaz. */
export async function hidratarCierres(hasta) {
  try {
    const ini = new Date(new Date(`${hasta}T00:00:00Z`).getTime() - 90 * 86400000).toISOString().slice(0, 10);
    const d = await cierresRango(ini, hasta);
    for (const [f, platos] of Object.entries(d)) {
      store.cierres[f] = Object.fromEntries(Object.entries(platos).map(([id, c]) => [id,
        { preparadas: c.preparadas, vendidas: c.vendidas, desechadas: c.desechadas, agotado: c.agotado }]));
    }
  } catch { /* sin servidor: se usan los cierres de este navegador */ }
}
