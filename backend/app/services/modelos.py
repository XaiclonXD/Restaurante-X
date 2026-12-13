"""Registro y carga de versiones del modelo (RF-11, RNF-07).

El modelo entrenado se guarda como archivo en backend/artifacts/ y su ficha (algoritmo, fecha,
métricas) en la tabla version_modelo.
"""
from pathlib import Path
import joblib
from sqlalchemy.orm import Session
from app.core.config import RAIZ
from app.ml.entrenamiento import ModeloEntrenado
from app.repositories import modelos as repo
from app.services import plan as servicio_plan

ARTIFACTS = RAIZ / "artifacts"


def ruta_artefacto(version_id: int) -> Path:
    return ARTIFACTS / f"modelo_v{version_id}.joblib"


def registrar(s: Session, m: ModeloEntrenado, activar: bool = True) -> tuple[int, int]:
    """Guarda una nueva versión (activa si `activar`) y, si se activa, las predicciones de los próximos 7 días.
    Una versión que no se activa solo se conserva en el historial (RF-11).

    Escribe en version_modelo (INSERT y UPDATE de la bandera `activa`) y en prediccion (INSERT).
    Quien llama debe abrir la transacción (`with s.begin():`); si algo falla, nada queda a medias
    y el archivo del modelo se borra.
    """
    m.info["version"] = None
    metricas = {k: m.info[k] for k in ("wape_modelo", "wape_ingenuo", "wape_candidatos", "algoritmo_id") if k in m.info} \
        | {"error_por_plato": m.error_por_plato}
    v = repo.crear_version(s, m.info["algoritmo"], m.info["entrenado_con_dias"], metricas, m.info["datos"])
    m.version_id = m.info["version"] = v.id
    ARTIFACTS.mkdir(exist_ok=True)
    ruta = ruta_artefacto(v.id)
    try:
        joblib.dump(m, ruta)
        n = 0
        if activar:
            repo.activar(s, v)
            n = predecir_semana(s, m)
        s.flush()
    except Exception:
        ruta.unlink(missing_ok=True)
        raise
    return v.id, n


def cargar_activo(s: Session) -> ModeloEntrenado | None:
    """Modelo de la versión activa, o None si no hay ninguna o falta su archivo."""
    v = repo.version_activa(s)
    if v is None or not ruta_artefacto(v.id).exists():
        return None
    return joblib.load(ruta_artefacto(v.id))


def predecir_semana(s: Session, m: ModeloEntrenado) -> int:
    """Genera y guarda las predicciones de los próximos 7 días con el modelo `m`."""
    ultima = servicio_plan.ultima_fecha_ventas(s)
    pred = servicio_plan.semana(s, m, ultima + servicio_plan.un_dia())
    return repo.guardar_predicciones(s, m.version_id, pred["dias"])
