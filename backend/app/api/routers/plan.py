from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import modelo_activo, usuario_actual
from app.api.schemas import PlanSemana
from app.core.db import get_session
from app.ml.entrenamiento import ModeloEntrenado
from app.services import plan as servicio

router = APIRouter(prefix="/api/plan", tags=["plan"], dependencies=[Depends(usuario_actual)])


@router.get("/semana", response_model=PlanSemana)
def plan_semana(desde: date, s: Session = Depends(get_session), m: ModeloEntrenado = Depends(modelo_activo)):
    """Predicción de 7 días: porciones sugeridas, rango esperado, razones del modelo y clima."""
    try:
        return servicio.semana(s, m, desde)
    except servicio.FueraDeHorizonte as e:
        raise HTTPException(400, str(e)) from e
