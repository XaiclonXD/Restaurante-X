"""Herramientas (tools) del asistente. SOLO LECTURA: el LLM consulta, nunca escribe.

Todo número que el asistente diga sale de aquí (modelo, SQL), nunca de lo que el LLM "recuerde".
Cada tool devuelve un dict pequeño: los modelos locales de 3B se confunden con respuestas largas.
"""
from __future__ import annotations

from datetime import date, timedelta

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app.ml.entrenamiento import ModeloEntrenado
from app.repositories import catalogo as repo_cat, ventas as repo_ventas
from app.llm import rag
from app.services import compras as srv_compras, plan as srv_plan, ventas as srv_ventas


def crear_herramientas(s: Session, m: ModeloEntrenado) -> list:
    """Tools ligadas a una sesión de base de datos y al modelo activo."""
    cache: dict = {}

    def _plan() -> dict:
        if "plan" not in cache:  # un solo cálculo por conversación
            cache["plan"] = srv_plan.semana(s, m, repo_ventas.ultima_fecha(s) + timedelta(days=1))
        return cache["plan"]

    def _fecha(texto: str) -> str | None:
        try:
            f = date.fromisoformat(texto.strip())
        except ValueError:
            return None
        return f.isoformat() if f.isoformat() in _plan()["dias"] else None

    @tool
    def plan_del_dia(fecha: str) -> dict:
        """Porciones sugeridas y esperadas de cada plato para UN día. fecha en formato AAAA-MM-DD
        (solo hay pronóstico para los próximos 7 días)."""
        f = _fecha(fecha)
        if f is None:
            return {"error": f"Sin pronóstico para {fecha}. Fechas válidas: {', '.join(_plan()['dias'])}"}
        nombres = {p.id: p.nombre for p in repo_cat.platos_activos(s)}
        return {"fecha": f, "clima": _plan()["clima"][f],
                "platos": [{"plato": nombres[pid], "porciones_a_preparar": p["sugerido"], "venta_esperada": p["esperado"],
                            "rango_de_venta": [p["bajo"], p["alto"]], "razones": [r["texto"] for r in p["razones"]]}
                           for pid, p in _plan()["dias"][f].items()]}

    @tool
    def lista_de_compras(desde: str, dias: int = 1) -> dict:
        """Insumos a comprar (cantidad y unidad) para `dias` días desde la fecha `desde` (AAAA-MM-DD). Usa dias=1 si preguntan por un solo día."""
        fechas = [(date.fromisoformat(desde) + timedelta(days=i)).isoformat() for i in range(max(1, min(dias, 7)))
                  ] if _fecha(desde) else []
        fechas = [f for f in fechas if f in _plan()["dias"]]
        if not fechas:
            return {"error": f"Sin pronóstico para {desde}. Fechas válidas: {', '.join(_plan()['dias'])}"}
        return {"cubre": f"{len(fechas)} día(s): del {fechas[0]} al {fechas[-1]}", "insumos": srv_compras.lista_compras(s, _plan(), fechas)}

    @tool
    def ventas_recientes(plato: str, dias: int = 14) -> dict:
        """Unidades vendidas por día de un plato en los últimos `dias` días. `plato` es el nombre o el id."""
        platos = repo_cat.platos_activos(s)
        p = next((x for x in platos if plato.strip().lower() in (x.id.lower(), x.nombre.lower())), None)
        if p is None:
            return {"error": f"Plato desconocido. Platos: {', '.join(x.nombre for x in platos)}"}
        h = repo_ventas.historia(s)
        h = h[h["plato"] == p.id].sort_values("fecha").tail(max(1, min(dias, 60)))
        return {"plato": p.nombre, "ventas": {r.fecha.date().isoformat(): int(r.vendidas) for r in h.itertuples()}}

    @tool
    def resumen_de_ventas(desde: str, hasta: str) -> dict:
        """Total vendido de TODOS los platos entre dos fechas (AAAA-MM-DD), con la variación frente al periodo anterior.
        Úsala para 'ventas de la semana pasada' o 'cómo vendimos estos días'."""
        try:
            return srv_ventas.resumen(s, date.fromisoformat(desde.strip()), date.fromisoformat(hasta.strip()))
        except (ValueError, srv_ventas.RangoInvalido) as e:
            return {"error": f"Rango inválido: {e}"}

    @tool
    def informacion_del_modelo() -> dict:
        """Qué modelo predice la demanda, con cuántos días de datos se entrenó y qué tan preciso es (WAPE)."""
        i = m.info
        return {"algoritmo": i["algoritmo"], "dias_de_entrenamiento": i["entrenado_con_dias"],
                "wape_modelo_pct": round(i["wape_modelo"] * 100, 1), "wape_ingenuo_pct": round(i["wape_ingenuo"] * 100, 1),
                "datos": "ventas reales" if i["datos"] == "pos" else "SINTÉTICOS (de demostración)"}

    @tool
    def buscar_en_documentos(consulta: str) -> dict:
        """Busca en el manual de uso, las recetas y las notas de cierre. Úsala para preguntas de cómo funciona
        el sistema, qué significa un término, qué lleva una receta o qué se anotó en un cierre. NO para cifras."""
        try:
            res = rag.buscar(s, consulta)
        except Exception as e:  # Ollama caído, extensión o tabla sin crear: el asistente sigue con las demás tools
            return {"error": f"Búsqueda de documentos no disponible ({type(e).__name__})."}
        return {"resultados": res} if res else {"resultados": [], "aviso": "No encontré nada relacionado."}

    return [buscar_en_documentos, resumen_de_ventas, plan_del_dia, lista_de_compras, ventas_recientes, informacion_del_modelo]
