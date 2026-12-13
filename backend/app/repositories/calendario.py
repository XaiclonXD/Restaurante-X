"""Acceso a calendario, eventos y clima. Solo lectura."""
from datetime import date
import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session
from app.domain.models import ClimaDiario, DiaCalendario, EventoLocal


def dias(s: Session, desde: date, hasta: date) -> pd.DataFrame:
    """Una fila por fecha: festivo, periodo académico y efecto combinado de los eventos locales."""
    base = pd.DataFrame(
        s.execute(select(DiaCalendario.fecha, DiaCalendario.festivo, DiaCalendario.periodo)
                  .where(DiaCalendario.fecha.between(desde, hasta))).all(),
        columns=["fecha", "nombre_festivo", "periodo"])
    ev = pd.DataFrame(
        s.execute(select(EventoLocal.fecha, EventoLocal.nombre, EventoLocal.efecto)
                  .where(EventoLocal.fecha.between(desde, hasta))).all(),
        columns=["fecha", "nombre", "efecto"])
    if ev.empty:
        base["efecto_evento"], base["nombre_evento"] = 0.0, None
    else:
        agg = ev.groupby("fecha").agg(efecto_evento=("efecto", "sum"), nombre_evento=("nombre", " + ".join)).reset_index()
        base = base.merge(agg, on="fecha", how="left")
    base["fecha"] = pd.to_datetime(base["fecha"])
    return base


def clima(s: Session, desde: date, hasta: date) -> pd.DataFrame:
    filas = s.execute(select(ClimaDiario.fecha, ClimaDiario.lluvia_mm, ClimaDiario.temp_c)
                      .where(ClimaDiario.fecha.between(desde, hasta))).all()
    df = pd.DataFrame(filas, columns=["fecha", "lluvia", "temp"])
    df["fecha"] = pd.to_datetime(df["fecha"])
    return df


def guardar_clima(s: Session, filas: list[dict], origen: str) -> int:
    """filas: [{fecha: date, lluvia_mm, temp_c}]. Actualiza si la fecha ya existe (ON CONFLICT DO UPDATE)."""
    if not filas:
        return 0
    ins = pg_insert(ClimaDiario).values([{**f, "origen": origen} for f in filas])
    s.execute(ins.on_conflict_do_update(
        index_elements=["fecha"], set_={c: ins.excluded[c] for c in ("lluvia_mm", "temp_c", "origen")}))
    return len(filas)
