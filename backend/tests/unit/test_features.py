import numpy as np
import pandas as pd
from app.ml.features import LAGS, caracteristicas


def _base(n=40):
    f = pd.date_range("2026-01-05", periods=n)   # empieza en lunes
    ventas = pd.DataFrame({"fecha": f, "plato": "sopa", "vendidas": np.arange(n, dtype=float)})
    clima = pd.DataFrame({"fecha": f, "lluvia": 0.0, "temp": 15.0})
    dias = pd.DataFrame({"fecha": f, "nombre_festivo": None, "periodo": "clases", "efecto_evento": 0.0, "nombre_evento": None})
    return ventas, clima, dias


def test_rezagos_usan_solo_el_pasado():
    v, c, d = _base()
    df = caracteristicas(v, c, d)
    fila = df.iloc[30]
    for lag in LAGS:
        assert fila[f"lag{lag}"] == fila["vendidas"] - lag
    assert df.iloc[3]["lag7"] != df.iloc[3]["lag7"]       # NaN: no hay 7 días atrás


def test_banderas_de_calendario():
    v, c, d = _base()
    d.loc[2, "nombre_festivo"] = "Festivo X"
    d.loc[5, "periodo"] = "parciales"
    d.loc[6, "periodo"] = "vacaciones"
    d.loc[7, ["efecto_evento", "nombre_evento"]] = [-0.3, "Paro"]
    df = caracteristicas(v, c, d)
    assert df.loc[2, "festivo"] == 1 and df["festivo"].sum() == 1
    assert df.loc[5, "parciales"] == 1 and df.loc[6, "vacaciones"] == 1
    assert df.loc[7, "evento"] == -0.3
    assert df.loc[0, "dow"] == 0                            # lunes


def test_clima_faltante_usa_el_promedio_del_mes():           # RNF-04
    v, c, d = _base()
    c = c.drop(index=10)
    c.loc[c["fecha"] < "2026-01-20", "lluvia"] = 6.0
    df = caracteristicas(v, c, d)
    assert not df["lluvia"].isna().any()
    assert df.loc[10, "lluvia"] > 0


def test_lluvia_normalizada_se_limita_a_1():
    v, c, d = _base()
    c["lluvia"] = 50.0
    assert caracteristicas(v, c, d)["lluvia_f"].max() == 1.0
