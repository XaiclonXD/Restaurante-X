"""Construcción de variables de entrada (documento maestro, 6.3).

Para predecir hasta 7 días adelante, los rezagos usan solo ventas con 7 o más días de antigüedad.
"""
import numpy as np
import pandas as pd

LAGS = (7, 14, 21, 28)


def caracteristicas(ventas: pd.DataFrame, clima: pd.DataFrame, dias: pd.DataFrame) -> pd.DataFrame:
    """Una fila por (fecha, plato).

    ventas: fecha, plato, vendidas (NaN en los días futuros).
    clima:  fecha, lluvia, temp.
    dias:   fecha, nombre_festivo, periodo, efecto_evento, nombre_evento.
    """
    df = (ventas.merge(clima[["fecha", "lluvia", "temp"]], on="fecha", how="left")
                .merge(dias, on="fecha", how="left")
                .sort_values(["plato", "fecha"]).reset_index(drop=True))

    # RNF-04: si falta el clima de un día, se usa el promedio histórico del mes.
    mes = df["fecha"].dt.month
    for col in ("lluvia", "temp"):
        df[col] = df[col].fillna(df.groupby(mes)[col].transform("mean")).fillna(df[col].mean())

    g = df.groupby("plato")["vendidas"]
    for lag in LAGS:
        df[f"lag{lag}"] = g.shift(lag)
    df["media_lags"] = df[[f"lag{lag}" for lag in LAGS]].mean(axis=1)

    df["dow"] = df["fecha"].dt.day_of_week
    df["festivo"] = df["nombre_festivo"].notna().astype(int)
    periodo = df["periodo"].fillna("clases")
    df["parciales"] = (periodo == "parciales").astype(int)
    df["vacaciones"] = (periodo == "vacaciones").astype(int)
    df["evento"] = df["efecto_evento"].fillna(0.0)
    df["lluvia_f"] = np.minimum(df["lluvia"], 12) / 12
    return df


def matriz(df: pd.DataFrame, plato_ids) -> pd.DataFrame:
    dow = pd.get_dummies(df["dow"], prefix="dow").reindex(columns=[f"dow_{i}" for i in range(7)], fill_value=0)
    pl = pd.get_dummies(df["plato"], prefix="p").reindex(columns=[f"p_{p}" for p in plato_ids], fill_value=0)
    num = df[["festivo", "parciales", "vacaciones", "evento", "lluvia_f", "media_lags", "lag7"]]
    return pd.concat([dow, pl, num], axis=1).astype(float)
