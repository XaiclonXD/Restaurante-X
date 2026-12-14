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

Pruebas: `cd backend && .venv/Scripts/python.exe -m pytest` (unitarias, no tocan la base). Las de integración
(`-m integracion`) usan una base aparte, `restaurante_test`, que crean y vacían ellas mismas.

## Asistente (modelo local)

Pestaña **Asistente**: conversa sobre el plan, las compras, las ventas y el manual. Corre con un modelo local
(Ollama), así que ningún dato sale del equipo. Si Ollama no está, solo esa pantalla lo avisa; el resto sigue igual.

- **Modelos** (`ollama pull ...`): `llama3.2:3b` para conversar y `nomic-embed-text` para buscar en documentos.
  Se cambian con `LLM_MODELO` y `EMBEDDINGS_MODELO` en `backend/.env`. `qwen3:4b` se probó y se descartó: siempre
  razona antes de responder y tarda ~30 s.
- **Qué hace**: el modelo elige entre herramientas de **solo lectura** (plan del día, lista de compras, ventas
  recientes, información del modelo, búsqueda en documentos). Las cifras salen del modelo de predicción y de SQL,
  nunca del LLM. No escribe en la base.
- **Memoria**: una conversación por usuario, guardada en el esquema `asistente` de PostgreSQL; el modelo solo ve
  los últimos 12 mensajes.
- **RAG**: solo para texto (manual, recetas, notas del cierre). Requiere la migración `0002` (extensión pgvector)
  y `python -m scripts.indexar_documentos`, que pide confirmación porque escribe en `documento_chunk`.
- **Probar sin interfaz**: `python -m scripts.probar_llm` (velocidad) y `python -m scripts.probar_asistente`.
- **Eventos locales** (`app/llm/eventos.py`): convierte una frase en un evento propuesto. El LLM extrae nombre y
  efecto; la fecha la interpreta código, porque el modelo de 3B no acierta fechas. Solo propone, no guarda.

Limitación: es un modelo pequeño; las cifras son correctas porque vienen de las herramientas, pero la redacción
puede fallar.

## Notebook

`notebooks/01_modelo_demanda.ipynb` evalúa el motor de predicción con un conjunto público de otro restaurante
(Taigel 2019, Mendeley Data, CC BY 4.0; ver `notebooks/datos/FUENTE.md`) y usa el mismo código de `backend/app/ml/`.

```bash
cd notebooks
../backend/.venv/Scripts/python.exe -m jupyter nbconvert --to notebook --execute --inplace 01_modelo_demanda.ipynb
```
(Dependencias extra en `notebooks/requirements-notebooks.txt`.) Las pruebas automáticas: `cd backend && .venv/Scripts/python.exe -m pytest`.
