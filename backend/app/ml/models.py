"""Modelos candidatos y evaluación: ingenuo estacional, Ridge y bosque aleatorio."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from .features import matriz


def wape(real, pred) -> float:
    real, pred = np.asarray(real, float), np.asarray(pred, float)
    return float(np.abs(real - pred).sum() / max(real.sum(), 1e-9))


def entrenar(df: pd.DataFrame, plato_ids, algoritmo: str):
    d = df.dropna(subset=["lag28"])
    if algoritmo == "ridge":
        m = Ridge(alpha=1.0)
    elif algoritmo == "bosque":
        m = RandomForestRegressor(n_estimators=200, min_samples_leaf=3, random_state=0, n_jobs=-1)
    else:
        raise ValueError(f"Algoritmo desconocido: {algoritmo}")
    m.fit(matriz(d, plato_ids), d["vendidas"])
    return m


def predecir(modelo, df: pd.DataFrame, plato_ids) -> np.ndarray:
    return np.clip(modelo.predict(matriz(df, plato_ids)), 0, None)


def backtest(df: pd.DataFrame, plato_ids, dias_prueba: int = 60) -> pd.DataFrame:
    """Origen fijo: entrena con lo anterior a los últimos `dias_prueba` días y evalúa en ellos (WAPE)."""
    corte = df["fecha"].max() - pd.Timedelta(days=dias_prueba - 1)
    train, test = df[df["fecha"] < corte], df[df["fecha"] >= corte].dropna(subset=["lag28"])
    salidas = {"ingenuo": test["lag7"].to_numpy()}
    for nombre in ("ridge", "bosque"):
        salidas[nombre] = predecir(entrenar(train, plato_ids, nombre), test, plato_ids)
    filas = []
    for nombre, pred in salidas.items():
        filas.append({"modelo": nombre, "plato": "TOTAL", "wape": wape(test["vendidas"], pred)})
        for p in plato_ids:
            mk = (test["plato"] == p).to_numpy()
            filas.append({"modelo": nombre, "plato": p, "wape": wape(test["vendidas"][mk], pred[mk])})
    return pd.DataFrame(filas).pivot(index="plato", columns="modelo", values="wape")
