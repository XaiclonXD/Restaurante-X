"""Punto de entrada. Uso (desde backend/): .venv/Scripts/python.exe -m uvicorn app.main:app"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routers import asistente, auth, cierre, indicadores, plan, salud, usuarios, ventas
from app.jobs import scheduler as planificador
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.ml.entrenamiento import entrenar_bundle
from app.repositories import catalogo as repo_cat, ventas as repo_ventas
from app.services import modelos as srv_modelos
from app.services.plan import construir_historia

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.modelo = None
    try:
        with SessionLocal() as s:
            app.state.modelo = srv_modelos.cargar_activo(s)
            if app.state.modelo:
                log.info("Modelo cargado: versión %s", app.state.modelo.version_id)
            elif repo_ventas.ultima_fecha(s) is None:
                log.warning("No hay ventas en la base de datos: el modelo no se entrena.")
            else:
                log.warning("No hay versión registrada: se entrena en memoria. Use scripts.entrenar para registrarla.")
                ids = [p.id for p in repo_cat.platos_activos(s)]
                app.state.modelo = entrenar_bundle(construir_historia(s), ids, repo_ventas.origen_predominante(s))
    except Exception:
        log.exception("No se pudo preparar el modelo; la API arranca sin él.")
    sch = None
    if get_settings().scheduler_activo:
        sch = planificador.crear(app)
        sch.start()
        log.info("Tareas programadas activas: %s", [j.id for j in sch.get_jobs()])
    yield
    if sch:
        sch.shutdown(wait=False)


app = FastAPI(title="Restaurante X: predicción de demanda", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_methods=["GET", "POST"], allow_headers=["*"])
app.include_router(salud.router)
app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(plan.router)
app.include_router(asistente.router)
app.include_router(ventas.router)
app.include_router(cierre.router)
app.include_router(indicadores.router)
