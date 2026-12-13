from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import usuario_actual
from app.api.schemas import LoginIn, SesionOut, UsuarioOut
from app.core.db import get_session
from app.domain.models import Usuario
from app.services import usuarios as servicio

router = APIRouter(prefix="/api/auth", tags=["acceso"])


@router.post("/login", response_model=SesionOut)
def login(datos: LoginIn, s: Session = Depends(get_session)):
    try:
        res = servicio.autenticar(s, datos.correo, datos.clave)
    except servicio.DemasiadosIntentos:
        raise HTTPException(429, "Demasiados intentos. Espere 5 minutos.")
    if res is None:
        raise HTTPException(401, "Correo o contraseña incorrectos.")
    token, u = res
    return SesionOut(token=token, usuario=UsuarioOut.model_validate(u))


@router.get("/yo", response_model=UsuarioOut)
def yo(u: Usuario = Depends(usuario_actual)):
    return u
