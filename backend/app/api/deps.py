"""Dependencias compartidas de las rutas."""
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.core.db import get_session
from app.core.security import leer_token
from app.domain.models import Usuario
from app.ml.entrenamiento import ModeloEntrenado
from app.repositories import usuarios as repo_usuarios

_bearer = HTTPBearer(auto_error=False)


def modelo_activo(request: Request) -> ModeloEntrenado:
    m = getattr(request.app.state, "modelo", None)
    if m is None:
        raise HTTPException(503, "El modelo todavía no está disponible (¿la base de datos tiene ventas?).")
    return m


def usuario_actual(cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
                   s: Session = Depends(get_session)) -> Usuario:
    datos = leer_token(cred.credentials) if cred else None
    u = repo_usuarios.por_id(s, int(datos["sub"])) if datos else None
    if u is None or not u.activo:
        raise HTTPException(401, "Sesión no válida o vencida.", headers={"WWW-Authenticate": "Bearer"})
    return u


def requiere_admin(u: Usuario = Depends(usuario_actual)) -> Usuario:
    if u.rol != "administrador":
        raise HTTPException(403, "Esta acción es solo para el administrador.")
    return u
