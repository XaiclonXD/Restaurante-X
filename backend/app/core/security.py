"""Contraseñas con argon2 (nunca en claro, RNF-05) y tokens JWT firmados."""
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from .config import get_settings

_ph = PasswordHasher()
_HASH_FALSO = _ph.hash("no-es-una-clave-real")  # para gastar el mismo tiempo si el correo no existe


def hash_clave(clave: str) -> str:
    return _ph.hash(clave)


def verificar_clave(clave: str, hash_guardado: str | None) -> bool:
    try:
        return _ph.verify(hash_guardado or _HASH_FALSO, clave) and hash_guardado is not None
    except (VerificationError, InvalidHashError):
        return False


def crear_token(usuario_id: int, rol: str) -> str:
    cfg = get_settings()
    exp = datetime.now(timezone.utc) + timedelta(hours=cfg.jwt_horas)
    return jwt.encode({"sub": str(usuario_id), "rol": rol, "exp": exp}, cfg.jwt_secret, algorithm="HS256")


def leer_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
