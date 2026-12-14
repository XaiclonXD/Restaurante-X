"""Ventas y clima SINTÉTICOS para desarrollo. No son datos del restaurante.

Sirven para que el sistema corra de punta a punta y para probar el pipeline de modelos.
Los resultados de exactitud sobre estos datos NO son evidencia para el FPI: los efectos
(día, festivo, lluvia, periodo) los inventa este generador y el modelo solo los redescubre.
"""
from datetime import date
import numpy as np
import pandas as pd
from scripts import calendario as cal
from app.catalogo import PLATOS

DIA = [0.0, 0.02, 0.0, 0.05, 0.12, 0.08, -0.4]  # lun … dom
PERIODO = {"clases": 0.0, "parciales": -0.08, "vacaciones": -0.38}


def clima(desde: date, hasta: date, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    filas = []
    for d in cal.rango(desde, hasta):
        base = rng.choice([0, 0, 2, 6, 12, 18])
        lluvia = round(float(base) * (0.6 + rng.random() * 0.8))
        temp = round(13.5 + rng.random() * 4 - lluvia * 0.08, 1)
        filas.append({"fecha": pd.Timestamp(d), "lluvia": lluvia, "temp": temp})
    return pd.DataFrame(filas)


def ventas(desde: date, hasta: date, seed: int = 11, clima_df: pd.DataFrame | None = None,
           ajuste=None) -> pd.DataFrame:
    """Una fila por (fecha, plato) con las unidades vendidas.

    clima_df: clima ya generado (fecha, lluvia, temp) para que las ventas sean coherentes con el guardado.
    ajuste:   función (fecha, plato_id) -> factor multiplicativo, para simular cambios de tendencia.
    """
    rng = np.random.default_rng(seed)
    cl = (clima_df if clima_df is not None else clima(desde, hasta)).set_index("fecha")
    filas = []
    for d in cal.rango(desde, hasta):
        c = cl.loc[pd.Timestamp(d)]
        for p in PLATOS:
            wd = d.weekday()
            f = 1 + DIA[wd] + (p["viernes"] if wd == 4 else 0)
            f *= 1 + PERIODO[cal.periodo(d)]
            if cal.es_festivo(d):
                f *= 1 - 0.45
            if c.lluvia >= 4:
                f *= 1 + p["lluvia"] * min(1, c.lluvia / 12)
            ev = cal.evento(d)
            if ev:
                f *= 1 + ev[1]
            if ajuste:
                f *= ajuste(d, p["id"])
            mu = max(0.0, p["base"] * f)
            filas.append({"fecha": pd.Timestamp(d), "plato": p["id"], "vendidas": int(rng.poisson(mu))})
    return pd.DataFrame(filas)
