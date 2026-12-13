# Restaurante X: predicción de demanda de platos

Sistema del FPI-07 y del documento maestro (Sistemas Inteligentes, Grupo B, Universidad de Pamplona).
Todo el proyecto vive en esta carpeta.

```
restaurante/
  frontend/            Vue 3 + Vite (pnpm)
  backend/             FastAPI + PostgreSQL + motor de predicción (Python, entorno propio en backend/.venv)
  notebooks/           Notebook de evaluación del modelo con datos públicos (datos/ lleva su atribución)
  docker-compose.yml   PostgreSQL con pgvector
  .gitignore
```

## Cómo ejecutarlo (desde esta carpeta)

```bash
# 1. Base de datos (requiere Docker Desktop abierto)
docker compose --env-file backend/.env up -d db

# 2. Backend  → http://localhost:8000  (documentación en /docs)
cd backend
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m uvicorn app.main:app

# 3. Frontend → http://localhost:5173
cd frontend
pnpm install
pnpm dev
```

`backend/.env` guarda la contraseña de la base y no se sube a git; la plantilla es `backend/.env.example`.

## Estado

Datos de demostración (ventas sintéticas cargadas con `backend/scripts/seed_demo.py`).
La API ya lee de PostgreSQL con esta separación en capas (`backend/app/`):

| Capa | Carpeta | Qué hace |
|---|---|---|
| Rutas | `api/` | HTTP, contratos (`schemas.py`) y dependencias |
| Servicios | `services/` | Reglas de negocio (plan de preparación) |
| Repositorios | `repositories/` | Consultas a la base de datos |
| Motor de predicción | `ml/` | Variables, modelos, evaluación y explicación |
| Dominio / núcleo | `domain/`, `core/` | Tablas SQLAlchemy, configuración y conexión |

Hecho: modelo versionado (`version_modelo`, `prediccion`), tareas programadas (desactivadas por defecto,
`SCHEDULER_ACTIVO=true` para activarlas) y acceso con roles (administrador y jefe de cocina, contraseñas con argon2).

## Acceso de demostración

Los usuarios se crean con `python -m scripts.seed_usuarios` (correos `admin@restaurante.local` y
`cocina@restaurante.local`). Sus contraseñas están en `backend/.env` (`SEED_ADMIN_PASSWORD`, `SEED_COCINA_PASSWORD`).

Pendiente: pruebas automáticas y asistente de IA.

## Notebook

`notebooks/01_modelo_demanda.ipynb` evalúa el motor de predicción con un conjunto público de otro restaurante
(Taigel 2019, Mendeley Data, CC BY 4.0; ver `notebooks/datos/FUENTE.md`) y usa el mismo código de `backend/app/ml/`.

```bash
cd notebooks
../backend/.venv/Scripts/python.exe -m jupyter nbconvert --to notebook --execute --inplace 01_modelo_demanda.ipynb
```
(Dependencias extra en `notebooks/requirements-notebooks.txt`.) Las pruebas automáticas: `cd backend && .venv/Scripts/python.exe -m pytest`.
