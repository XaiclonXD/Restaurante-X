"""Planificador (documento maestro 6.1): predicción nocturna y reentrenamiento mensual."""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.services import modelos as srv_modelos, tareas

log = logging.getLogger("uvicorn.error")


def _nocturna(app: FastAPI) -> None:
    try:
        if app.state.modelo is None:
            log.warning("Predicción nocturna omitida: no hay modelo activo.")
            return
        with SessionLocal() as s:
            n = tareas.prediccion_nocturna(s, app.state.modelo)
        log.info("Predicción nocturna: %s filas guardadas.", n)
    except Exception:
        log.exception("Falló la predicción nocturna; se conserva la última válida (RNF-04).")


def _mensual(app: FastAPI) -> None:
    try:
        with SessionLocal() as s:
            candidato, activo = tareas.reentrenar_mensual(s)
            if activo:
                app.state.modelo = srv_modelos.cargar_activo(s)
        log.info("Reentrenamiento: versión %s %s.", candidato.version_id, "activada" if activo else "guardada sin activar")
    except Exception:
        log.exception("Falló el reentrenamiento; sigue la versión activa.")


def crear(app: FastAPI) -> BackgroundScheduler:
    cfg = get_settings()
    hh, mm = (int(x) for x in cfg.hora_prediccion.split(":"))
    sch = BackgroundScheduler(timezone=cfg.zona_horaria)
    sch.add_job(_nocturna, "cron", hour=hh, minute=mm, args=[app], id="prediccion_nocturna",
                coalesce=True, misfire_grace_time=3600)
    sch.add_job(_mensual, "cron", day=cfg.dia_reentrenamiento, hour=3, minute=0, args=[app], id="reentrenamiento_mensual",
                coalesce=True, misfire_grace_time=6 * 3600)
    return sch
