"""Lista de compras: porciones sugeridas del plan × cantidad de cada insumo por porción (RF-08)."""
from sqlalchemy.orm import Session
from app.repositories import catalogo as repo_cat


def lista_compras(s: Session, plan: dict, fechas: list[str]) -> list[dict]:
    """`plan` es el resultado de `services.plan.semana`. Devuelve insumos ordenados por nombre."""
    recetas: dict[str, list] = {}
    for plato_id, ins_id, nombre, unidad, qty in repo_cat.recetas(s):
        recetas.setdefault(plato_id, []).append((ins_id, nombre, unidad, qty))
    tot: dict[str, dict] = {}
    for f in fechas:
        for plato_id, pred in plan["dias"].get(f, {}).items():
            for ins_id, nombre, unidad, qty in recetas.get(plato_id, []):
                it = tot.setdefault(ins_id, {"insumo": nombre, "unidad": unidad, "cantidad": 0.0})
                it["cantidad"] += qty * pred["sugerido"]
    return sorted(({**v, "cantidad": round(v["cantidad"], 2)} for v in tot.values()), key=lambda x: x["insumo"])
