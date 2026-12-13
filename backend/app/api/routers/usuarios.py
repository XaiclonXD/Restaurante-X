from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import requiere_admin
from app.api.schemas import UsuarioNuevo, UsuarioOut
from app.core.db import get_session
from app.domain.models import Usuario
from app.repositories import usuarios as repo
from app.services import usuarios as servicio

router = APIRouter(prefix="/api/usuarios", tags=["usuarios"])


@router.get("", response_model=list[UsuarioOut])
def listar(_: Usuario = Depends(requiere_admin), s: Session = Depends(get_session)):
    return repo.listar(s)


@router.post("", response_model=UsuarioOut, status_code=201)
def crear(datos: UsuarioNuevo, _: Usuario = Depends(requiere_admin), s: Session = Depends(get_session)):
    try:
        u = servicio.crear_usuario(s, datos.nombre, datos.correo, datos.rol, datos.clave)
        s.commit()
    except (servicio.CorreoYaExiste, IntegrityError):
        s.rollback()
        raise HTTPException(409, "Ya existe un usuario con ese correo.")
    return u
