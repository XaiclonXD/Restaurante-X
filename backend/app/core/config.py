"""Configuración del backend. Lee variables de entorno y del archivo backend/.env."""
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")

    postgres_user: str = "restaurante"
    postgres_password: str
    postgres_db: str = "restaurante"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    jwt_secret: str
    jwt_horas: int = 12
    seed_admin_password: str | None = None
    seed_cocina_password: str | None = None

    cors_origins: list[str] = ["http://localhost:5173"]

    # Tareas programadas (RF-06, RF-11). Desactivadas por defecto: escriben en la base de datos.
    scheduler_activo: bool = False
    zona_horaria: str = "America/Bogota"
    hora_prediccion: str = "02:00"        # cada noche: clima + predicción de 7 días
    dia_reentrenamiento: int = 1          # cada mes: reentrenar y comparar con la versión activa
    latitud: float = 7.375                # Pamplona, Norte de Santander
    longitud: float = -72.648

    # Asistente (LLM). Solo modelos locales servidos por Ollama.
    llm_proveedor: str = "ollama"
    llm_modelo: str = "llama3.2:3b"
    ollama_url: str = "http://localhost:11434"
    llm_timeout_s: int = 120
    embeddings_modelo: str = "nomic-embed-text"   # 768 dimensiones

    @property
    def database_url(self) -> str:
        return (f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
                f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}")


@lru_cache
def get_settings() -> Settings:
    return Settings()
