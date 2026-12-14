from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import usuario_actual
from app.api.schemas import CierreIn
from app.core.db import get_session
from app.services import cierre as servicio
from app.services.ventas import RangoInvalido, validar_rango

router = APIRouter(prefix="/api/cierre", tags=["cierre"], dependencies=[Depends(usuario_actual)])


@router.get("")
def cierres(desde: date, hasta: date, s: Session = Depends(get_session)) -> dict:
    """Cierres guardados entre dos fechas: { fecha: { plato: {preparadas, vendidas, desechadas, agotado, nota} } }."""
    try:
        validar_rango(desde, hasta)
    except RangoInvalido as e:
        raise HTTPException(400, str(e)) from e
    return servicio.del_rango(s, desde, hasta)


@router.post("", status_code=204)
def guardar(datos: CierreIn, s: Session = Depends(get_session)):
    """Guarda o corrige el cierre de un día (jefe de cocina y administrador). Solo escribe registro_cierre."""
    try:
        servicio.guardar(s, datos.fecha, {pid: f.model_dump() for pid, f in datos.platos.items()})
        s.commit()
    except servicio.CierreInvalido as e:
        s.rollback()
        raise HTTPException(400, str(e)) from e
