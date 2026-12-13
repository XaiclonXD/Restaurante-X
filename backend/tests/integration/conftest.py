"""Pruebas de integración: SOLO contra la base de PRUEBA (`restaurante_test`), nunca la real.

Garantías:
  * La URL se arma con el nombre fijo `restaurante_test`; antes de usarla se comprueba con `select current_database()`.
  * Cada prueba corre dentro de una transacción que se revierte al terminar: no queda ningún dato.
  * `pytest` por defecto NO las ejecuta. Para correrlas:  python -m pytest -m integracion
"""
from datetime import date, timedelta

import pytest
from dotenv import dotenv_values
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, insert, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.catalogo import PLATOS
from app.core.config import RAIZ, get_settings
from app.domain.models import ClimaDiario, DiaCalendario, EventoLocal, Plato, VentaDiaria

DB_PRUEBA = "restaurante_test"
ULTIMA = date(2025, 11, 29)           # última fecha de ventas de `datos_demo`


def _url(db: str) -> URL:
    """Credenciales de backend/.env (no de las variables de entorno falsas que usan las pruebas unitarias)."""
    env, cfg = dotenv_values(RAIZ / ".env"), get_settings()
    return URL.create("postgresql+psycopg", env.get("POSTGRES_USER", cfg.postgres_user),
                      env.get("POSTGRES_PASSWORD", cfg.postgres_password), env.get("POSTGRES_HOST", cfg.postgres_host),
                      int(env.get("POSTGRES_PORT", cfg.postgres_port)), db)


@pytest.fixture(scope="session")
def engine_prueba():
    admin = create_engine(_url("postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as c:
            if not c.scalar(text("select 1 from pg_database where datname = :n"), {"n": DB_PRUEBA}):
                c.execute(text(f'CREATE DATABASE "{DB_PRUEBA}"'))
    except Exception as e:  # sin Docker / sin PostgreSQL
        pytest.skip(f"PostgreSQL no disponible: {e}")
    finally:
        admin.dispose()

    url = _url(DB_PRUEBA)
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("script_location", str(RAIZ / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url.render_as_string(hide_password=False).replace("%", "%%"))
    command.upgrade(cfg, "head")        # prueba también que las migraciones se aplican de cero

    engine = create_engine(url)
    with engine.connect() as c:
        assert c.scalar(text("select current_database()")) == DB_PRUEBA, "¡la conexión NO es la base de prueba!"
    yield engine
    engine.dispose()


@pytest.fixture()
def s(engine_prueba):
    """Sesión dentro de una transacción externa que siempre se revierte."""
    conn = engine_prueba.connect()
    tx = conn.begin()
    sesion = Session(bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False)
    yield sesion
    sesion.close()
    tx.rollback()
    conn.close()


@pytest.fixture()
def con_datos(s, datos_demo):
    """Catálogo, ventas, clima, calendario y eventos de demostración dentro de la transacción de prueba."""
    ventas, clima, dias = datos_demo
    s.add_all(Plato(id=p["id"], nombre=p["nombre"], categoria="Prueba", precio=10000, margen_k=p["k"]) for p in PLATOS)
    s.flush()
    s.execute(insert(VentaDiaria), [{"fecha": r.fecha.date(), "plato_id": r.plato, "unidades": int(r.vendidas), "origen": "sintetico"}
                                    for r in ventas.itertuples()])
    s.execute(insert(ClimaDiario), [{"fecha": r.fecha.date(), "lluvia_mm": float(r.lluvia), "temp_c": float(r.temp), "origen": "sintetico"}
                                    for r in clima.itertuples()])
    s.execute(insert(DiaCalendario), [{"fecha": r.fecha.date(), "festivo": r.nombre_festivo, "periodo": r.periodo}
                                      for r in dias.itertuples()])
    s.add_all(EventoLocal(fecha=r.fecha.date(), nombre=r.nombre_evento, efecto=float(r.efecto_evento))
              for r in dias.itertuples() if r.nombre_evento)
    s.flush()
    return {"ventas": ventas, "clima": clima, "dias": dias}
