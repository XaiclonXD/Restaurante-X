"""Servicio del asistente: una conversación por usuario, con memoria en PostgreSQL."""
from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy.orm import Session

from app.llm.asistente import crear_asistente
from app.llm.memoria import hilo, memoria_postgres
from app.ml.entrenamiento import ModeloEntrenado


def conversar(s: Session, m: ModeloEntrenado, usuario_id: int, texto: str) -> dict:
    """Envía `texto` al asistente y devuelve la respuesta y las herramientas que consultó en este turno."""
    with memoria_postgres() as mem:
        agente = crear_asistente(s, m, checkpointer=mem)
        previos = len((agente.get_state(hilo(usuario_id)).values or {}).get("messages", []))
        r = agente.invoke({"messages": [{"role": "user", "content": texto}]}, hilo(usuario_id))
    nuevos = r["messages"][previos:]
    usadas = [c["name"] for msg in nuevos for c in (getattr(msg, "tool_calls", None) or [])]
    return {"respuesta": str(r["messages"][-1].content).strip(), "herramientas": usadas}


def historial(usuario_id: int) -> list[dict]:
    """Mensajes visibles de la conversación (lo que dijo el usuario y lo que respondió el asistente)."""
    with memoria_postgres() as mem:
        t = mem.get_tuple(hilo(usuario_id))
    msgs = (t.checkpoint["channel_values"].get("messages", []) if t else [])
    return [{"rol": "usuario" if isinstance(x, HumanMessage) else "asistente", "texto": str(x.content)}
            for x in msgs
            if isinstance(x, HumanMessage) or (isinstance(x, AIMessage) and x.content and not x.tool_calls)]
