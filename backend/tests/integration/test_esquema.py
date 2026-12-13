import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect
from app.core.db import Base
from app.domain import models  # noqa: F401

pytestmark = pytest.mark.integracion

TABLAS = {"plato", "insumo", "receta_insumo", "venta_diaria", "dia_calendario", "evento_local", "clima_diario",
          "version_modelo", "prediccion", "registro_cierre", "ajuste_plan", "usuario"}


def test_las_migraciones_crean_todas_las_tablas(engine_prueba):
    assert TABLAS <= set(inspect(engine_prueba).get_table_names())


def test_el_esquema_migrado_coincide_con_los_modelos(engine_prueba):
    """Si alguien cambia un modelo y olvida la migración, esta prueba falla."""
    with engine_prueba.connect() as c:
        diferencias = compare_metadata(MigrationContext.configure(c), Base.metadata)
    assert diferencias == []
