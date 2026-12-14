"""Servicio del asistente: una conversación por usuario, con memoria en PostgreSQL."""
from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage
from sqlalchemy.orm import Session

from app.llm.asistente import crear_asistente
from app.llm.charla import RESPUESTA_FALLIDA, es_llamada_suelta, respuesta_directa
from app.llm.intenciones import responder as responder_intencion
from app.llm.memoria import hilo, memoria_postgres
from app.ml.entrenamiento import ModeloEntrenado


def conversar(s: Session, m: ModeloEntrenado, usuario_id: int, texto: str) -> dict:
    """Envía `texto` al asistente y devuelve la respuesta y las herramientas que consultó en este turno."""
    cfg = hilo(usuario_id)
    with memoria_postgres() as mem:
        agente = crear_asistente(s, m, checkpointer=mem)
        directa = respuesta_directa(texto)
        if directa:  # charla trivial: sin LLM, pero queda en la conversación para que el historial sea coherente
            agente.update_state(cfg, {"messages": [HumanMessage(texto), AIMessage(directa)]})
            return {"respuesta": directa, "herramientas": []}
        resuelta = responder_intencion(s, m, texto)  # preguntas comunes: respuesta exacta por código, sin LLM
        if resuelta:
            agente.update_state(cfg, {"messages": [HumanMessage(texto), AIMessage(resuelta["respuesta"])]})
            return dict(resuelta)
        previos = len((agente.get_state(cfg).values or {}).get("messages", []))
        r = agente.invoke({"messages": [{"role": "user", "content": texto}]}, cfg)
        nuevos = r["messages"][previos:]
        usadas = [c["name"] for msg in nuevos for c in (getattr(msg, "tool_calls", None) or [])]
        final = r["messages"][-1]
        respuesta = str(final.content).strip()
        if not respuesta or es_llamada_suelta(respuesta):  # el modelo escribió una llamada como texto: no se muestra
            agente.update_state(cfg, {"messages": [RemoveMessage(id=final.id), AIMessage(RESPUESTA_FALLIDA)]})
            return {"respuesta": RESPUESTA_FALLIDA, "herramientas": usadas}
    return {"respuesta": respuesta, "herramientas": usadas}


def reiniciar(usuario_id: int) -> None:
    """Borra la conversación del usuario (solo su hilo, en el esquema `asistente`)."""
    with memoria_postgres() as mem:
        mem.delete_thread(hilo(usuario_id)["configurable"]["thread_id"])


def historial(usuario_id: int) -> list[dict]:
    """Mensajes visibles de la conversación (lo que dijo el usuario y lo que respondió el asistente)."""
    with memoria_postgres() as mem:
        t = mem.get_tuple(hilo(usuario_id))
    msgs = (t.checkpoint["channel_values"].get("messages", []) if t else [])
    return [{"rol": "usuario" if isinstance(x, HumanMessage) else "asistente", "texto": str(x.content)}
            for x in msgs
            if isinstance(x, HumanMessage) or (isinstance(x, AIMessage) and x.content and not x.tool_calls)]
