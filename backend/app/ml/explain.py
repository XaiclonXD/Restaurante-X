"""Explicación contrafactual: cuánto cambia la salida del modelo al quitar cada factor."""
import numpy as np
import pandas as pd
from .models import predecir

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
PERIODO_TXT = {"parciales": "Exámenes finales en la U", "vacaciones": "Vacaciones en la U"}


def explicar(modelo, df: pd.DataFrame, plato_ids, pred: np.ndarray, umbral: float = 0.03) -> list[list[dict]]:
    """Por cada fila de `df`, una lista [{pct, texto, tipo}] ordenada por peso."""
    base = np.maximum(pred, 1e-6)

    def efecto(cambios: dict) -> np.ndarray:
        alt = df.copy()
        for col, val in cambios.items():
            alt[col] = val
        return base / np.maximum(predecir(modelo, alt, plato_ids), 1e-6) - 1

    promedio_dias = np.mean([predecir(modelo, df.assign(dow=i), plato_ids) for i in range(7)], axis=0)
    e_dia = base / np.maximum(promedio_dias, 1e-6) - 1
    e_fest = efecto({"festivo": 0})
    e_per = efecto({"parciales": 0, "vacaciones": 0})
    e_llu = efecto({"lluvia_f": 0.0})
    e_evt = efecto({"evento": 0.0})

    salida = []
    for i, (_, r) in enumerate(df.iterrows()):
        razones: list[dict] = []

        def add(pct, texto, tipo):
            if abs(pct) >= umbral:
                razones.append({"pct": float(pct), "texto": texto, "tipo": tipo})

        add(e_dia[i], DIAS[int(r["dow"])].capitalize(), "dia")
        if r["parciales"]:
            add(e_per[i], PERIODO_TXT["parciales"], "parciales")
        if r["vacaciones"]:
            add(e_per[i], PERIODO_TXT["vacaciones"], "vacaciones")
        if r["festivo"]:
            add(e_fest[i], f"Festivo: {r['nombre_festivo']}", "festivo")
        if r["lluvia"] >= 4:
            add(e_llu[i], f"Lluvia ({int(r['lluvia'])} mm)", "clima")
        if r["evento"]:
            add(e_evt[i], r["nombre_evento"] or "Evento local", "evento")
        razones.sort(key=lambda x: -abs(x["pct"]))
        salida.append(razones)
    return salida
