"""Acceso a las ventas diarias. Solo lectura."""
from datetime import date
import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.domain.models import VentaDiaria


def ultima_fecha(s: Session) -> date | None:
    return s.scalar(select(func.max(VentaDiaria.fecha)))


def origen_predominante(s: Session) -> str:
    """'pos' si hay ventas reales; 'sintetico' si todas son de demostración."""
    reales = s.scalar(select(func.count()).select_from(VentaDiaria).where(VentaDiaria.origen == "pos"))
    return "pos" if reales else "sintetico"


def historia(s: Session) -> pd.DataFrame:
    filas = s.execute(select(VentaDiaria.fecha, VentaDiaria.plato_id, VentaDiaria.unidades)).all()
    df = pd.DataFrame(filas, columns=["fecha", "plato", "vendidas"])
    df["fecha"] = pd.to_datetime(df["fecha"])
    return df
