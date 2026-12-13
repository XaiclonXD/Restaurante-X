"""Entrena los candidatos, elige el mejor por validación temporal (RF-11) y calcula su error por plato."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from .models import entrenar, predecir, wape

ALGORITMOS = {"ridge": "Regresión Ridge", "bosque": "Bosque aleatorio (200 árboles)"}
MARGEN_EMPATE = 0.005   # si Ridge queda a menos de 0,5 puntos de WAPE del bosque, gana Ridge (más simple y explicable)


@dataclass
class ModeloEntrenado:
    modelo: object
    plato_ids: list[str]
    error_por_plato: dict[str, float]   # RMSE en la prueba; define el rango y el margen de seguridad
    info: dict                          # algoritmo, días de entrenamiento, WAPE del modelo y del ingenuo
    version_id: int | None = None       # RNF-07: versión registrada en la base (None si aún no se guarda)


def elegir_algoritmo(wapes: dict[str, float]) -> str:
    """Regla de selección: menor WAPE; en empate técnico (< 0,5 puntos) se prefiere Ridge."""
    return "ridge" if wapes["ridge"] <= wapes["bosque"] + MARGEN_EMPATE else "bosque"


def entrenar_bundle(hist: pd.DataFrame, plato_ids: list[str], datos: str, dias_prueba: int = 60) -> ModeloEntrenado:
    corte = hist["fecha"].max() - pd.Timedelta(days=dias_prueba - 1)
    train = hist[hist["fecha"] < corte]
    prueba = hist[hist["fecha"] >= corte].dropna(subset=["lag28"]).copy()

    # Validación temporal: cada candidato se entrena con lo anterior y se evalúa en los últimos días.
    predicciones = {alg: predecir(entrenar(train, plato_ids, alg), prueba, plato_ids) for alg in ALGORITMOS}
    wapes = {alg: wape(prueba["vendidas"], p) for alg, p in predicciones.items()}
    elegido = elegir_algoritmo(wapes)

    prueba["pred"] = predicciones[elegido]
    error = {p: float(np.sqrt(((g.vendidas - g.pred) ** 2).mean())) for p, g in prueba.groupby("plato")}
    info = {
        "algoritmo": ALGORITMOS[elegido],
        "algoritmo_id": elegido,
        "entrenado_con_dias": int(hist["fecha"].nunique()),
        "wape_modelo": round(wapes[elegido], 4),
        "wape_ingenuo": round(wape(prueba["vendidas"], prueba["lag7"]), 4),
        "wape_candidatos": {alg: round(w, 4) for alg, w in wapes.items()},
        "datos": datos,
    }
    return ModeloEntrenado(entrenar(hist, plato_ids, elegido), plato_ids, error, info)
