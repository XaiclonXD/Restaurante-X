"""Versiones del modelo y predicciones guardadas (RNF-07)."""
from datetime import date
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session
from app.domain.models import Prediccion, VersionModelo


def version_activa(s: Session) -> VersionModelo | None:
    return s.scalar(select(VersionModelo).where(VersionModelo.activa).order_by(VersionModelo.id.desc()))


def crear_version(s: Session, algoritmo: str, dias: int, metricas: dict, datos: str) -> VersionModelo:
    v = VersionModelo(algoritmo=algoritmo, entrenado_con_dias=dias, metricas=metricas, activa=False, datos=datos)
    s.add(v)
    s.flush()  # asigna el id
    return v


def activar(s: Session, version: VersionModelo) -> None:
    """Deja una sola versión activa."""
    s.execute(update(VersionModelo).where(VersionModelo.activa).values(activa=False))
    version.activa = True


def guardar_predicciones(s: Session, version_id: int, dias: dict[str, dict]) -> int:
    """dias: {fecha_iso: {plato_id: predicción}} con el formato que devuelve services.plan.semana.

    Si ya existe la predicción de esa fecha, plato y versión, se actualiza (INSERT ... ON CONFLICT DO UPDATE).
    """
    filas = [{"fecha": date.fromisoformat(f), "plato_id": pid, "version_id": version_id, "esperado": p["esperado"],
              "bajo": p["bajo"], "alto": p["alto"], "sugerido": p["sugerido"], "razones": p["razones"]}
             for f, por_plato in dias.items() for pid, p in por_plato.items()]
    if not filas:
        return 0
    ins = pg_insert(Prediccion).values(filas)
    s.execute(ins.on_conflict_do_update(
        index_elements=["fecha", "plato_id", "version_id"],
        set_={c: ins.excluded[c] for c in ("esperado", "bajo", "alto", "sugerido", "razones")} | {"generada_en": func.now()}))
    return len(filas)


def predicciones_rango(s: Session, desde: date, hasta: date) -> list[tuple[date, str, int, float]]:
    """(fecha, plato_id, version_id, esperado) guardadas; si una fecha tiene varias versiones, solo la más reciente."""
    q = (select(Prediccion.fecha, Prediccion.plato_id, Prediccion.version_id, Prediccion.esperado)
         .where(Prediccion.fecha.between(desde, hasta)).order_by(Prediccion.fecha, Prediccion.plato_id, Prediccion.version_id.desc()))
    vistos, out = set(), []
    for f, p, v, e in s.execute(q):
        if (f, p) not in vistos:
            vistos.add((f, p))
            out.append((f, p, int(v), float(e)))
    return out
