"""Carga datos de DEMOSTRACIÓN (sintéticos) en una base vacía. Una sola transacción.

Uso (desde backend/):  .venv/Scripts/python.exe -m scripts.seed_demo
Se niega a correr si alguna de las tablas ya tiene filas.
"""
from datetime import date, timedelta
from sqlalchemy import func, select
from scripts import calendario as cal, sintetico
from app.catalogo import INSUMOS, PLATO_META, PLATOS
from app.core.db import SessionLocal
from app.domain.models import (ClimaDiario, DiaCalendario, Insumo, Plato, RecetaInsumo, VentaDiaria)

DESDE, HASTA = date(2025, 2, 3), date(2026, 11, 29)
TABLAS = (Plato, Insumo, RecetaInsumo, DiaCalendario, ClimaDiario, VentaDiaria)


def main() -> None:
    with SessionLocal() as s:
        for t in TABLAS:
            n = s.scalar(select(func.count()).select_from(t))
            if n:
                raise SystemExit(f"Abortado: {t.__tablename__} ya tiene {n} filas. No se inserta nada.")

        s.rollback()  # cierra la transacción de lectura de las verificaciones
        with s.begin():  # una sola transacción: todo o nada
            s.add_all(Insumo(id=i, nombre=n, unidad=u, grupo=g) for i, (n, u, g) in INSUMOS.items())
            s.add_all(Plato(id=p["id"], nombre=p["nombre"], categoria=PLATO_META[p["id"]][0],
                            precio=PLATO_META[p["id"]][1], margen_k=p["k"]) for p in PLATOS)
            s.flush()
            s.add_all(RecetaInsumo(plato_id=p["id"], insumo_id=i, cantidad=q)
                      for p in PLATOS for i, q in p["receta"].items())
            s.add_all(DiaCalendario(fecha=d, festivo=cal.nombre_festivo(d), periodo=cal.periodo(d))
                      for d in cal.rango(DESDE, HASTA + timedelta(days=14)))
            clima = sintetico.clima(DESDE, HASTA + timedelta(days=14))
            s.add_all(ClimaDiario(fecha=r.fecha.date(), lluvia_mm=float(r.lluvia), temp_c=float(r.temp), origen="sintetico")
                      for r in clima.itertuples())
            ventas = sintetico.ventas(DESDE, HASTA)
            s.add_all(VentaDiaria(fecha=r.fecha.date(), plato_id=r.plato, unidades=int(r.vendidas), origen="sintetico")
                      for r in ventas.itertuples())

        for t in TABLAS:
            print(f"{t.__tablename__:16}", s.scalar(select(func.count()).select_from(t)))


if __name__ == "__main__":
    main()
