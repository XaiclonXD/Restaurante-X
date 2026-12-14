"""Cierres del día (registro_cierre): lo que se preparó, vendió y desechó por plato."""
from datetime import date
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session
from app.domain.models import RegistroCierre


def rango(s: Session, desde: date, hasta: date) -> list[RegistroCierre]:
    return list(s.scalars(select(RegistroCierre).where(RegistroCierre.fecha.between(desde, hasta))
                          .order_by(RegistroCierre.fecha, RegistroCierre.plato_id)))


def guardar(s: Session, fecha: date, filas: dict[str, dict]) -> int:
    """Guarda (o corrige) el cierre de un día: INSERT ... ON CONFLICT DO UPDATE por (fecha, plato).
    Solo escribe `registro_cierre`; no toca las ventas ni las predicciones. Quien llama abre la transacción."""
    if not filas:
        return 0
    valores = [{"fecha": fecha, "plato_id": pid, "preparadas": f["preparadas"], "vendidas": f["vendidas"],
                "desechadas": f["desechadas"], "agotado": f["agotado"], "nota": f.get("nota")} for pid, f in filas.items()]
    ins = pg_insert(RegistroCierre).values(valores)
    s.execute(ins.on_conflict_do_update(
        index_elements=["fecha", "plato_id"],
        set_={c: ins.excluded[c] for c in ("preparadas", "vendidas", "desechadas", "agotado", "nota")}))
    return len(valores)
