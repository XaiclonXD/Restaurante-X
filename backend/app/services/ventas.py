"""Consultas de ventas ya ocurridas (solo lectura)."""
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.repositories import catalogo as repo_cat, ventas as repo_ventas

MAX_DIAS = 92


class RangoInvalido(ValueError):
    pass


def validar_rango(desde: date, hasta: date) -> None:
    if hasta < desde:
        raise RangoInvalido("La fecha final es anterior a la inicial.")
    if (hasta - desde).days + 1 > MAX_DIAS:
        raise RangoInvalido(f"El rango máximo es de {MAX_DIAS} días.")


def matriz(s: Session, desde: date, hasta: date) -> dict:
    """Ventas por día y por plato. Los días sin ventas registradas no aparecen en `ventas`."""
    validar_rango(desde, hasta)
    platos = repo_cat.platos_activos(s)
    ventas: dict[str, dict[str, int]] = {}
    for f, pid, u in repo_ventas.rango(s, desde, hasta):
        ventas.setdefault(f.isoformat(), {})[pid] = u
    fechas = [(desde + timedelta(days=i)).isoformat() for i in range((hasta - desde).days + 1)]
    return {"fechas": fechas, "platos": [{"id": p.id, "nombre": p.nombre} for p in platos], "ventas": ventas,
            "totales": {f: sum(v.values()) for f, v in ventas.items()}, "origen": repo_ventas.origen_predominante(s)}


def resumen(s: Session, desde: date, hasta: date) -> dict:
    """Total vendido por plato en el rango y variación frente al rango anterior de igual duración."""
    validar_rango(desde, hasta)
    dias = (hasta - desde).days + 1
    nombres = {p.id: p.nombre for p in repo_cat.platos_activos(s)}

    def por_plato(a: date, b: date) -> dict[str, int]:
        tot: dict[str, int] = {}
        for _, pid, u in repo_ventas.rango(s, a, b):
            tot[pid] = tot.get(pid, 0) + u
        return tot

    actual = por_plato(desde, hasta)
    previo = por_plato(desde - timedelta(days=dias), desde - timedelta(days=1))
    filas = [{"plato": nombres[pid], "unidades": u, "anterior": previo.get(pid, 0)} for pid, u in actual.items() if pid in nombres]
    filas.sort(key=lambda x: -x["unidades"])
    return {"desde": desde.isoformat(), "hasta": hasta.isoformat(), "dias": dias, "platos": filas,
            "total": sum(f["unidades"] for f in filas), "total_anterior": sum(f["anterior"] for f in filas)}
