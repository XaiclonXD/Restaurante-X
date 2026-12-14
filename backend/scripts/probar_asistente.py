"""Prueba del asistente contra la base real. SOLO LECTURA (consulta ventas y carga el modelo guardado).

    python -m scripts.probar_asistente
"""
import time
from datetime import timedelta

from app.core.db import SessionLocal
from app.llm.asistente import crear_asistente
from app.llm.eventos import proponer_evento
from app.repositories import ventas as repo_ventas
from app.services import modelos as srv_modelos

PREGUNTAS = [
    "¿Qué modelo predice la demanda y qué tan preciso es?",
    "¿Cuántas porciones de cada plato debo preparar mañana?",
    "¿Qué insumos compro para mañana?",
    "¿Cómo le fue en ventas al ejecutivo estos últimos 5 días?",
]


def main() -> None:
    with SessionLocal() as s:
        m = srv_modelos.cargar_activo(s)
        manana = repo_ventas.ultima_fecha(s) + timedelta(days=1)
        print(f"Último día con ventas: {manana - timedelta(days=1)}  (el pronóstico empieza el {manana})\n")
        agente = crear_asistente(s, m)
        for q in PREGUNTAS:
            t = time.perf_counter()
            r = agente.invoke({"messages": [{"role": "user", "content": q.replace("mañana", f"el {manana}")}]})
            usadas = [c["name"] for msg in r["messages"] for c in (getattr(msg, "tool_calls", None) or [])]
            print(f"P: {q}\n   tools: {usadas}  ({time.perf_counter() - t:.1f} s)\nR: {r['messages'][-1].content}\n")
        e = proponer_evento("Hay paro de transportadores el 19 de noviembre de 2026, creemos que baja un 30%")
        print("Evento propuesto:", e)


if __name__ == "__main__":
    main()
