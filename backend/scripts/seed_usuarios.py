"""Crea los dos usuarios de demostración (administrador y jefe de cocina) en una tabla `usuario` vacía.

Las contraseñas se leen de backend/.env (SEED_ADMIN_PASSWORD y SEED_COCINA_PASSWORD) y se guardan solo como hash.
Uso (desde backend/):  .venv/Scripts/python.exe -m scripts.seed_usuarios
"""
from sqlalchemy import func, select
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.domain.models import Usuario
from app.services import usuarios as servicio

USUARIOS = [
    ("Administración", "admin@restaurante.local", "administrador", "seed_admin_password"),
    ("Cocina", "cocina@restaurante.local", "jefe_cocina", "seed_cocina_password"),
]


def main() -> None:
    cfg = get_settings()
    with SessionLocal() as s:
        n = s.scalar(select(func.count()).select_from(Usuario))
        if n:
            raise SystemExit(f"Abortado: usuario ya tiene {n} filas. No se inserta nada.")
        faltan = [v for *_, v in USUARIOS if not getattr(cfg, v)]
        if faltan:
            raise SystemExit(f"Abortado: falta {', '.join(v.upper() for v in faltan)} en backend/.env")
        s.rollback()
        with s.begin():
            for nombre, correo, rol, var in USUARIOS:
                servicio.crear_usuario(s, nombre, correo, rol, getattr(cfg, var))
        print(f"Usuarios creados: {len(USUARIOS)} ({', '.join(c for _, c, *_ in USUARIOS)}). Contraseñas en backend/.env")


if __name__ == "__main__":
    main()
