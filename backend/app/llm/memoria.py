"""Memoria del asistente (NB04): historial de conversación persistente en PostgreSQL.

- Corto plazo: el checkpointer de LangGraph guarda cada conversación (thread_id) en el esquema aparte
  `asistente`, separado de las tablas del negocio. Sobrevive a reinicios del servidor.
- Contexto acotado: un modelo de 3B pierde el hilo con historiales largos y su ventana es pequeña, así que
  cada llamada solo ve los últimos mensajes (se recorta lo enviado al modelo, no lo guardado).
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

import psycopg
from langchain.agents.middleware import before_model
from langchain_core.messages import BaseMessage, RemoveMessage, trim_messages
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph.message import REMOVE_ALL_MESSAGES
from psycopg.rows import dict_row

from app.core.config import get_settings

ESQUEMA = "asistente"
MAX_MENSAJES = 12


def _dsn() -> str:
    # psycopg quiere "postgresql://", no el prefijo de SQLAlchemy.
    return get_settings().database_url.replace("postgresql+psycopg://", "postgresql://", 1)


def hilo(usuario_id: int, conversacion: str = "principal") -> dict:
    """Config de LangGraph: una conversación por usuario, para que nadie vea la de otro."""
    return {"configurable": {"thread_id": f"usuario-{usuario_id}:{conversacion}"}}


def crear_esquema_memoria() -> None:
    """ESCRIBE en la base: crea el esquema `asistente` y las tablas del checkpointer. Idempotente, no borra nada."""
    with psycopg.connect(_dsn(), autocommit=True) as c:
        c.execute(f"CREATE SCHEMA IF NOT EXISTS {ESQUEMA}")
    with psycopg.connect(_dsn(), autocommit=True, row_factory=dict_row,
                         options=f"-c search_path={ESQUEMA}") as c:
        PostgresSaver(c).setup()


@contextmanager
def memoria_postgres() -> Iterator[PostgresSaver]:
    """Checkpointer sobre el esquema `asistente` (debe existir: ver crear_esquema_memoria)."""
    with psycopg.connect(_dsn(), autocommit=True, row_factory=dict_row,
                         options=f"-c search_path={ESQUEMA}") as c:
        yield PostgresSaver(c)


def recortar_mensajes(mensajes: list[BaseMessage], maximo: int = MAX_MENSAJES) -> list[BaseMessage]:
    """Últimos `maximo` mensajes, empezando siempre en un mensaje del usuario (no deja tool_calls huérfanos)."""
    return trim_messages(mensajes, strategy="last", max_tokens=maximo, token_counter=len,
                         start_on="human", include_system=False)


@before_model
def recorte_de_contexto(state, runtime):
    msgs = state["messages"]
    if len(msgs) <= MAX_MENSAJES:
        return None
    return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES), *recortar_mensajes(msgs)]}
