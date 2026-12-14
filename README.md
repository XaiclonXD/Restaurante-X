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

## Instalación en otro equipo (paso a paso)

Todo corre en un solo PC y funciona sin internet (el pronóstico del clima cae a promedios si no hay red).

**1. Requisitos**

| Programa | Para qué | Comprobar |
|---|---|---|
| Docker Desktop (abierto) | Base de datos PostgreSQL con pgvector | `docker --version` |
| Python 3.12 | Backend | `python --version` |
| Node 20+ y pnpm | Frontend (no usar npm) | `pnpm --version` (`corepack enable` si falta) |
| Ollama | Asistente con modelo local | `ollama --version` |
| Git | Clonar el repositorio | `git --version` |

Recursos: unos 8 GB de RAM libres y 6 GB de disco. Con tarjeta NVIDIA el chat responde en 1 a 3 s; sin ella,
en 10 a 30 s (el resto de la app no cambia).

**2. Descargar el proyecto y los modelos**

```bash
git clone https://github.com/XaiclonXD/Restaurante-X.git
cd Restaurante-X
ollama pull llama3.2:3b          # conversación (2 GB)
ollama pull nomic-embed-text     # búsqueda en documentos (274 MB)
```

**3. Configuración (`backend/.env`, no se sube a git)**

```bash
cd backend
cp .env.example .env             # en Windows: copy .env.example .env
```

Edite `.env` y ponga valores propios (genere cada secreto con
`python -c "import secrets; print(secrets.token_urlsafe(24))"`):
`POSTGRES_PASSWORD`, `JWT_SECRET`, `SEED_ADMIN_PASSWORD` y `SEED_COCINA_PASSWORD`. El resto puede quedar igual.

**4. Base de datos y backend** (desde `backend/`)

```bash
docker compose --env-file .env -f ../docker-compose.yml up -d db     # esperar a que quede "healthy"
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt           # Linux/Mac: .venv/bin/python
.venv/Scripts/python.exe -m alembic upgrade head                      # crea las tablas
.venv/Scripts/python.exe -m scripts.seed_demo                         # datos de demostración (base vacía)
.venv/Scripts/python.exe -m scripts.extender_demo                     # amplía los datos hasta el 13-dic-2026 (escribir EXTENDER)
.venv/Scripts/python.exe -m scripts.seed_usuarios                     # usuarios, con las claves de .env
.venv/Scripts/python.exe -m scripts.entrenar                          # escribir REGISTRAR cuando lo pida
.venv/Scripts/python.exe -m scripts.indexar_documentos                # escribir INDEXAR cuando lo pida
.venv/Scripts/python.exe -m uvicorn app.main:app --port 8000          # API en http://localhost:8000
```

`seed_demo` carga ventas sintéticas hasta el 29-nov-2026 y `extender_demo` las lleva hasta el 13-dic-2026 con un
escenario de cambios de tendencia (hamburguesa al alza, sopa a la baja, un pico de mute) y corrige el calendario
académico (parciales del 7 al 19 de dic). Con eso el primer día pronosticado es el 14-dic-2026, la fecha que usa el
frontend (`HOY` en `frontend/src/data/demo.js`). Si se omite `extender_demo`, el frontend pide una fecha sin pronóstico
y el Plan del día mostrará "Sin conexión con el modelo". `entrenar` debe correr **después** de `extender_demo`.
Todos son datos de demostración (origen `sintetico`); las ventas reales los reemplazarían.

**5. Frontend** (otra terminal, desde `frontend/`)

```bash
pnpm install
pnpm dev                          # http://localhost:5173
```

**6. Comprobar**: `http://localhost:8000/api/health` debe devolver `"ok":true`; abra `http://localhost:5173`,
inicie sesión (ver abajo) y pruebe la pestaña **Asistente**. Si Ollama está apagado, solo esa pestaña lo avisa.

**Problemas frecuentes**
- *"Correo o contraseña incorrectos"*: pegue solo el valor que va después del `=` en `.env`, sin espacios ni el nombre
  de la variable. Tras 5 intentos fallidos el acceso se bloquea 5 minutos (reiniciar el backend lo libera).
- *El Plan del día muestra "Sin conexión con el modelo"*: el backend no está corriendo o falta `scripts.entrenar`.
- *El Asistente dice "no disponible"*: abra Ollama y compruebe con `ollama list` que están los dos modelos.
- *Cambió la contraseña en `.env` después de crear los usuarios*: no se actualiza sola; los usuarios guardan el hash.
- Para repetir la carga desde cero: `docker compose ... down -v` borra la base (y TODOS sus datos) y se vuelve al paso 4.

## Credenciales de prueba

Los correos son fijos y las contraseñas están **solo en `backend/.env`** (no en el repositorio):

| Rol | Correo | Contraseña (variable de `.env`) |
|---|---|---|
| Administrador | `admin@restaurante.local` | `SEED_ADMIN_PASSWORD` |
| Jefe de cocina | `cocina@restaurante.local` | `SEED_COCINA_PASSWORD` |

El administrador ve todas las pantallas; el jefe de cocina no ve Indicadores ni Administración.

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
- **Preguntas comunes sin LLM** (`app/llm/intenciones.py`): plan de un día, compras, ventas pasadas ("la semana
  pasada", "ayer", "últimos N días", por plato), precisión del modelo y "cómo funciona…" (manual vía RAG) se responden
  con código, de forma exacta y al instante. El modelo pequeño solo atiende lo abierto.
- **Probar sin interfaz**: `python -m scripts.probar_llm` (velocidad) y `python -m scripts.probar_asistente`.
- **Eventos locales** (`app/llm/eventos.py`): convierte una frase en un evento propuesto. El LLM extrae nombre y
  efecto; la fecha la interpreta código, porque el modelo de 3B no acierta fechas. Solo propone, no guarda.

Limitación: es un modelo pequeño; las cifras son correctas porque vienen de las herramientas, pero la redacción
puede fallar.

## Ventas, cierre e indicadores con datos de la base

- **Plan del día**: el panel "Ventas de los días anteriores" (`GET /api/ventas`) muestra las ventas por plato y día
  (7, 14 o 28 días) como mapa de calor.
- **Cierre del día**: al guardarlo se escribe también en `registro_cierre` (`POST /api/cierre`) y se vuelve a leer al
  iniciar sesión (`GET /api/cierre`). El cierre **no** modifica `venta_diaria`: las ventas del sistema vienen del POS.
- **Indicadores**: el bloque "Qué tan bien acertó el modelo" (`GET /api/indicadores/modelo`) compara el pronóstico
  guardado con la venta real de días que ya pasaron. El desperdicio y los agotados del piloto salen del cierre diario
  guardado en la base (octubre, la línea base, sigue siendo de demostración: antes del piloto no hay cierres).

## Notebook

`notebooks/01_modelo_demanda.ipynb` evalúa el motor de predicción con un conjunto público de otro restaurante
(Taigel 2019, Mendeley Data, CC BY 4.0; ver `notebooks/datos/FUENTE.md`) y usa el mismo código de `backend/app/ml/`.

```bash
cd notebooks
../backend/.venv/Scripts/python.exe -m jupyter nbconvert --to notebook --execute --inplace 01_modelo_demanda.ipynb
```
(Dependencias extra en `notebooks/requirements-notebooks.txt`.) Las pruebas automáticas: `cd backend && .venv/Scripts/python.exe -m pytest`.
