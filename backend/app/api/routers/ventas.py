from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import usuario_actual
from app.api.schemas import VentasRango
from app.core.db import get_session
from app.repositories import ventas as repo_ventas
from app.services import ventas as servicio

router = APIRouter(prefix="/api/ventas", tags=["ventas"], dependencies=[Depends(usuario_actual)])


@router.get("", response_model=VentasRango)
def ventas(desde: date | None = None, hasta: date | None = None, s: Session = Depends(get_session)):
    """Ventas por día y plato. Sin parámetros: las últimas 14 fechas con ventas registradas."""
    ultima = repo_ventas.ultima_fecha(s)
    if ultima is None:
        raise HTTPException(404, "Todavía no hay ventas registradas.")
    hasta = hasta or ultima
    desde = desde or hasta - timedelta(days=13)
    try:
        return servicio.matriz(s, desde, hasta)
    except servicio.RangoInvalido as e:
        raise HTTPException(400, str(e)) from e
