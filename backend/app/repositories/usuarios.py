"""Acceso a usuarios."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.domain.models import Usuario


def por_id(s: Session, uid: int) -> Usuario | None:
    return s.get(Usuario, uid)


def por_correo(s: Session, correo: str) -> Usuario | None:
    return s.scalar(select(Usuario).where(Usuario.correo == correo.strip().lower()))


def listar(s: Session) -> list[Usuario]:
    return list(s.scalars(select(Usuario).order_by(Usuario.id)))


def crear(s: Session, nombre: str, correo: str, rol: str, clave_hash: str) -> Usuario:
    u = Usuario(nombre=nombre.strip(), correo=correo.strip().lower(), rol=rol, clave_hash=clave_hash)
    s.add(u)
    s.flush()
    return u
