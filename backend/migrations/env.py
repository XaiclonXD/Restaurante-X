"""Alembic: toma la URL y los modelos de la propia aplicación."""
from alembic import context
from sqlalchemy import create_engine
from app.core.config import get_settings
from app.core.db import Base
from app.domain import models  # noqa: F401  (registra las tablas)

target_metadata = Base.metadata
url = context.config.get_main_option("sqlalchemy.url") or get_settings().database_url  # las pruebas pasan su propia URL


def run_migrations_offline():
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    engine = create_engine(url)
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_offline() if context.is_offline_mode() else run_migrations_online()
