"""Tareas programadas (RF-06, RF-11). Cada función abre su propia transacción y es segura de repetir."""
import logging
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.integrations import clima as api_clima
from app.ml.entrenamiento import ModeloEntrenado, entrenar_bundle
from app.repositories import calendario as repo_cal, catalogo as repo_cat, modelos as repo_mod, ventas as repo_ventas
from app.services import modelos as srv_modelos, plan as srv_plan

log = logging.getLogger("uvicorn.error")


def refrescar_clima(s: Session) -> int:
    """Trae el pronóstico de 7 días. Si el servicio falla, no escribe nada y el modelo usará el promedio del mes."""
    cfg = get_settings()
    try:
        filas = api_clima.pronostico(cfg.latitud, cfg.longitud, 7, cfg.zona_horaria)
    except api_clima.ClimaNoDisponible as e:
        log.warning("Clima no disponible (%s): se usará el promedio histórico del mes.", e)
        return 0
    with s.begin():
        return repo_cal.guardar_clima(s, filas, "api")


def prediccion_nocturna(s: Session, m: ModeloEntrenado) -> int:
    """Clima nuevo + predicción de los próximos 7 días con la versión activa. Devuelve filas guardadas."""
    refrescar_clima(s)
    s.rollback()
    with s.begin():
        return srv_modelos.predecir_semana(s, m)


def reentrenar_mensual(s: Session) -> tuple[ModeloEntrenado, bool]:
    """Entrena un candidato y lo compara con la versión activa (RF-11).

    Siempre conserva la versión en el historial. Solo se activa si supera al pronóstico ingenuo y
    tiene menor WAPE que la activa. Devuelve (modelo candidato, si quedó activo).
    """
    ids = [p.id for p in repo_cat.platos_activos(s)]
    candidato = entrenar_bundle(srv_plan.construir_historia(s), ids, repo_ventas.origen_predominante(s))
    activa = repo_mod.version_activa(s)
    mejora = candidato.info["wape_modelo"] < candidato.info["wape_ingenuo"] and (
        activa is None or candidato.info["wape_modelo"] < activa.metricas["wape_modelo"])
    s.rollback()
    with s.begin():
        srv_modelos.registrar(s, candidato, activar=mejora)
    return candidato, mejora
