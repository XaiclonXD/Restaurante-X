"""Agente del asistente (NB03): el modelo decide qué herramienta de consulta usar y redacta la respuesta."""
from __future__ import annotations

from datetime import date, timedelta

from langchain.agents import create_agent
from sqlalchemy.orm import Session

from app.llm.herramientas import crear_herramientas
from app.llm.memoria import recorte_de_contexto
from app.llm.proveedor import obtener_modelo
from app.ml.entrenamiento import ModeloEntrenado
from app.repositories import ventas as repo_ventas
from app.services import plan as srv_plan

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

INSTRUCCIONES = """Eres el asistente del Restaurante X en Pamplona. Ayudas al jefe de cocina y al administrador.
Reglas:
- Responde siempre en español, breve y claro.
- Todas las cifras (porciones, insumos, ventas, precisión) deben salir de las herramientas. Si no tienes la
  cifra, llama a una herramienta; nunca inventes números.
- Si una herramienta devuelve error, dilo tal cual y sugiere una fecha válida.
- WAPE significa Error Porcentual Absoluto Ponderado (menor es mejor). No inventes otras definiciones.
- "Cuánto preparar" se responde con porciones_a_preparar; venta_esperada es solo la predicción central.
- Al dar una lista de compras, di siempre qué días cubre (campo "cubre").
- No hagas cálculos de fechas: usa exactamente las fechas de esta lista (el pronóstico no llega más lejos). Menciónalas solo si te preguntan por fechas:
{calendario}
- Si el mensaje no pide datos (saludo, charla), responde en una frase, sin herramientas.
- Nunca escribas JSON ni nombres de herramientas en tu respuesta: usa las herramientas o responde en texto.
- No puedes modificar nada: solo consultar y explicar."""


def crear_asistente(s: Session, m: ModeloEntrenado, checkpointer=None, **opciones_modelo):
    """`checkpointer`: memoria de la conversación (ver app.llm.memoria). Sin él, cada pregunta es independiente."""
    primera = repo_ventas.ultima_fecha(s) + timedelta(days=1)
    # "mañana" solo si el primer día pronosticado es realmente mañana (con datos de demostración puede no serlo)
    etiqueta = " (mañana)" if primera == date.today() + timedelta(days=1) else " (primer día del pronóstico)"
    calendario = "\n".join(f"  {DIAS[(primera + timedelta(days=i)).weekday()]} {primera + timedelta(days=i)}"
                           f"{etiqueta if i == 0 else ''}" for i in range(srv_plan.HORIZONTE_DIAS))
    return create_agent(obtener_modelo(**opciones_modelo), tools=crear_herramientas(s, m),
                        system_prompt=INSTRUCCIONES.format(calendario=calendario), checkpointer=checkpointer,
                        middleware=[recorte_de_contexto])
