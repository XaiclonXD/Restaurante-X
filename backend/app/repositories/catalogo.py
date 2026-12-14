"""Acceso al catálogo de platos. Solo lectura."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.domain.models import Insumo, Plato, RecetaInsumo


def platos_activos(s: Session) -> list[Plato]:
    return list(s.scalars(select(Plato).where(Plato.activo).order_by(Plato.id)))


def recetas(s: Session) -> list[tuple[str, str, str, str, float]]:
    """(plato_id, insumo_id, nombre_insumo, unidad, cantidad por porción) de todos los platos activos."""
    q = (select(RecetaInsumo.plato_id, Insumo.id, Insumo.nombre, Insumo.unidad, RecetaInsumo.cantidad)
         .join(Insumo, Insumo.id == RecetaInsumo.insumo_id)
         .join(Plato, Plato.id == RecetaInsumo.plato_id).where(Plato.activo))
    return [(a, b, c, d, float(e)) for a, b, c, d, e in s.execute(q)]
