"""Indicadores calculados con datos reales de la base: lo que el modelo predijo frente a lo que se vendió."""
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.repositories import modelos as repo_mod, ventas as repo_ventas
from app.services.ventas import validar_rango


def _wape(err: float, real: float) -> float | None:
    return round(err / real, 4) if real else None


def modelo_vs_realidad(s: Session, desde: date, hasta: date) -> dict:
    """Por día: ventas reales, predicción guardada y método ingenuo (la venta del mismo día de la semana anterior).

    Solo cuenta los días que tienen a la vez predicción guardada y venta real: es la evaluación honesta
    (el modelo no había visto esas ventas al predecir).
    """
    validar_rango(desde, hasta)
    reales = {(f, p): u for f, p, u in repo_ventas.rango(s, desde - timedelta(days=7), hasta)}
    por_dia: dict[date, dict] = {}
    for f, p, version, esperado in repo_mod.predicciones_rango(s, desde, hasta):
        if (f, p) not in reales:
            continue
        d = por_dia.setdefault(f, {"real": 0, "predicho": 0.0, "err": 0.0, "err_ing": 0.0, "versiones": set(), "ing_ok": True})
        real = reales[(f, p)]
        d["real"] += real
        d["predicho"] += esperado
        d["err"] += abs(esperado - real)
        d["versiones"].add(version)
        previo = reales.get((f - timedelta(days=7), p))
        if previo is None:
            d["ing_ok"] = False
        else:
            d["err_ing"] += abs(previo - real)
    dias = [{"fecha": f.isoformat(), "version": max(d["versiones"]), "real": d["real"], "predicho": round(d["predicho"]),
             "wape": _wape(d["err"], d["real"]), "wape_ingenuo": _wape(d["err_ing"], d["real"]) if d["ing_ok"] else None}
            for f, d in sorted(por_dia.items())]
    real_t = sum(d["real"] for d in por_dia.values())
    ing = [d for d in por_dia.values() if d["ing_ok"]]
    return {"dias": dias, "wape_modelo": _wape(sum(d["err"] for d in por_dia.values()), real_t),
            "wape_ingenuo": _wape(sum(d["err_ing"] for d in ing), sum(d["real"] for d in ing)) if ing else None}
