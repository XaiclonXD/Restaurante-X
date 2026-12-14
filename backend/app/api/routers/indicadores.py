from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import usuario_actual
from app.api.schemas import ModeloVsRealidad
from app.core.db import get_session
from app.repositories import ventas as repo_ventas
from app.services import indicadores as servicio
from app.services.ventas import RangoInvalido

router = APIRouter(prefix="/api/indicadores", tags=["indicadores"], dependencies=[Depends(usuario_actual)])


@router.get("/modelo", response_model=ModeloVsRealidad)
def modelo(desde: date | None = None, hasta: date | None = None, s: Session = Depends(get_session)):
    """Lo que el modelo predijo frente a lo que se vendió, en los días que ya tienen ambas cosas (por defecto, 28 días)."""
    ultima = repo_ventas.ultima_fecha(s)
    if ultima is None:
        raise HTTPException(404, "Todavía no hay ventas registradas.")
    hasta = hasta or ultima
    desde = desde or hasta - timedelta(days=27)
    try:
        return servicio.modelo_vs_realidad(s, desde, hasta)
    except RangoInvalido as e:
        raise HTTPException(400, str(e)) from e
