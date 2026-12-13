"""Ejecuta una tarea programada a mano.

Uso (desde backend/):
  .venv/Scripts/python.exe -m scripts.tarea clima --dry-run     # solo muestra el clima que traería; no escribe
  .venv/Scripts/python.exe -m scripts.tarea nocturna            # ESCRIBE: clima y predicciones de 7 días
  .venv/Scripts/python.exe -m scripts.tarea mensual             # ESCRIBE: reentrena y registra una versión
"""
import sys
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.integrations import clima as api_clima
from app.services import modelos as srv_modelos, tareas


def main() -> None:
    tarea, dry = (sys.argv[1] if len(sys.argv) > 1 else ""), "--dry-run" in sys.argv
    cfg = get_settings()
    if tarea == "clima" and dry:
        for f in api_clima.pronostico(cfg.latitud, cfg.longitud, 7, cfg.zona_horaria):
            print(f)
        print("Modo de prueba: no se escribió nada.")
        return
    if tarea not in ("clima", "nocturna", "mensual") or dry:
        raise SystemExit(__doc__)
    if input("Esta tarea ESCRIBE en la base de datos. Escriba ESCRIBIR para continuar: ").strip() != "ESCRIBIR":
        raise SystemExit("Cancelado: no se escribió nada.")
    with SessionLocal() as s:
        if tarea == "clima":
            print("Filas de clima guardadas:", tareas.refrescar_clima(s))
        elif tarea == "nocturna":
            m = srv_modelos.cargar_activo(s)
            if m is None:
                raise SystemExit("No hay versión activa del modelo.")
            print("Predicciones guardadas:", tareas.prediccion_nocturna(s, m))
        else:
            c, activo = tareas.reentrenar_mensual(s)
            print(f"Versión {c.version_id}: {'activada' if activo else 'guardada sin activar'}", c.info)


if __name__ == "__main__":
    main()
