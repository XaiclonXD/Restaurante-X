"""Plan de preparación: convierte la predicción del modelo en porciones sugeridas (RF-06, RF-07)."""
import math
from datetime import date, timedelta
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from app.ml.entrenamiento import ModeloEntrenado
from app.ml.explain import explicar
from app.ml.features import caracteristicas
from app.ml.models import predecir
from app.repositories import calendario as repo_cal, catalogo as repo_cat, ventas as repo_ventas

HORIZONTE_DIAS = 7


class FueraDeHorizonte(ValueError):
    """La fecha pedida no se puede pronosticar con los datos que hay."""


def _tipo_clima(lluvia: float) -> str:
    return "lluvia" if lluvia >= 8 else "llovizna" if lluvia > 0 else "nublado"


def ultima_fecha_ventas(s: Session) -> date:
    return repo_ventas.ultima_fecha(s)


def un_dia() -> timedelta:
    return timedelta(days=1)


def construir_historia(s: Session) -> pd.DataFrame:
    """Historia con todas las variables de entrada, lista para entrenar."""
    ventas = repo_ventas.historia(s)
    ini, fin = ventas["fecha"].min().date(), ventas["fecha"].max().date()
    return caracteristicas(ventas, repo_cal.clima(s, ini, fin), repo_cal.dias(s, ini, fin))


def semana(s: Session, m: ModeloEntrenado, desde: date) -> dict:
    ultima = repo_ventas.ultima_fecha(s)
    hasta = desde + timedelta(days=HORIZONTE_DIAS - 1)
    if ultima is None or not (ultima < desde and hasta <= ultima + timedelta(days=HORIZONTE_DIAS)):
        raise FueraDeHorizonte(
            f"Solo hay pronóstico entre {ultima + timedelta(days=1) if ultima else '—'} y "
            f"{ultima + timedelta(days=HORIZONTE_DIAS) if ultima else '—'}")

    platos = {p.id: p for p in repo_cat.platos_activos(s)}
    ventas = repo_ventas.historia(s)
    ini = ventas["fecha"].min().date()
    futuro = pd.DataFrame([{"fecha": pd.Timestamp(ultima + timedelta(days=i + 1)), "plato": pid, "vendidas": np.nan}
                           for i in range((hasta - ultima).days) for pid in m.plato_ids])
    df = caracteristicas(pd.concat([ventas, futuro], ignore_index=True),
                         repo_cal.clima(s, ini, hasta), repo_cal.dias(s, ini, hasta))
    obj = df[(df["fecha"] >= pd.Timestamp(desde)) & (df["fecha"] <= pd.Timestamp(hasta))].reset_index(drop=True)

    pred = predecir(m.modelo, obj, m.plato_ids)
    razones = explicar(m.modelo, obj, m.plato_ids, pred)

    dias: dict[str, dict] = {}
    clima: dict[str, dict] = {}
    for i, r in obj.iterrows():
        f = r["fecha"].date().isoformat()
        plato, err, y = platos[r["plato"]], m.error_por_plato[r["plato"]], float(pred[i])
        dias.setdefault(f, {})[plato.id] = {
            "platoId": plato.id, "fecha": f, "esperado": round(y),
            "bajo": max(0, round(y - 1.28 * err)), "alto": round(y + 1.28 * err),
            "sugerido": math.ceil(y + plato.margen_k * err), "razones": razones[i],
        }
        clima[f] = {"lluvia": int(r["lluvia"]), "temp": round(float(r["temp"]), 1), "tipo": _tipo_clima(r["lluvia"])}
    return {"dias": dias, "clima": clima, "info": m.info}
