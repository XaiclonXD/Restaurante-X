"""Entrena el modelo y lo registra como nueva versión activa.

Uso (desde backend/):
  .venv/Scripts/python.exe -m scripts.entrenar --dry-run   # entrena y muestra; NO escribe nada
  .venv/Scripts/python.exe -m scripts.entrenar             # escribe en la base de datos (pide confirmación escrita)
"""
import sys
from app.core.db import SessionLocal
from app.repositories import catalogo as repo_cat, ventas as repo_ventas
from app.ml.entrenamiento import entrenar_bundle
from app.services import modelos as srv_modelos, plan as srv_plan


def main() -> None:
    dry = "--dry-run" in sys.argv
    with SessionLocal() as s:
        ids = [p.id for p in repo_cat.platos_activos(s)]
        m = entrenar_bundle(srv_plan.construir_historia(s), ids, repo_ventas.origen_predominante(s))
        print("Modelo entrenado:", m.info)
        if dry:
            print("Modo de prueba: no se escribió nada en la base de datos.")
            return
        if input("Escriba REGISTRAR para guardar la versión y 49 predicciones en la base: ").strip() != "REGISTRAR":
            raise SystemExit("Cancelado: no se escribió nada.")
        s.rollback()  # cierra la transacción de lectura
        with s.begin():
            vid, n = srv_modelos.registrar(s, m)
        print(f"Versión {vid} registrada y activa; {n} predicciones guardadas.")


if __name__ == "__main__":
    main()
