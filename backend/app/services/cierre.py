"""Cierre del día: validación y guardado."""
from collections import defaultdict
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.repositories import catalogo as repo_cat, cierre as repo, ventas as repo_ventas
from app.services.plan import HORIZONTE_DIAS


class CierreInvalido(ValueError):
    pass


def del_rango(s: Session, desde: date, hasta: date) -> dict[str, dict[str, dict]]:
    out: dict[str, dict[str, dict]] = defaultdict(dict)
    for r in repo.rango(s, desde, hasta):
        out[r.fecha.isoformat()][r.plato_id] = {"preparadas": r.preparadas, "vendidas": r.vendidas, "desechadas": r.desechadas,
                                                 "agotado": r.agotado, "nota": r.nota}
    return dict(out)


def guardar(s: Session, fecha: date, filas: dict[str, dict]) -> int:
    """Valida y guarda. No guarda en `venta_diaria`: las ventas del sistema vienen del POS, el cierre solo mide."""
    ultima = repo_ventas.ultima_fecha(s)
    if ultima is not None and fecha > ultima + timedelta(days=HORIZONTE_DIAS):
        raise CierreInvalido("No se puede cerrar un día tan adelantado.")
    validos = {p.id for p in repo_cat.platos_activos(s)}
    desconocidos = sorted(set(filas) - validos)
    if desconocidos:
        raise CierreInvalido(f"Platos desconocidos: {', '.join(desconocidos)}")
    return repo.guardar(s, fecha, filas)
