"""Acceso al catálogo de platos. Solo lectura."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.domain.models import Plato


def platos_activos(s: Session) -> list[Plato]:
    return list(s.scalars(select(Plato).where(Plato.activo).order_by(Plato.id)))
