"""Reglas de usuarios y acceso (RF-12, RNF-05)."""
import time
from sqlalchemy.orm import Session
from app.core.security import crear_token, hash_clave, verificar_clave
from app.domain.models import Usuario
from app.repositories import usuarios as repo

ROLES = ("administrador", "jefe_cocina")
MAX_INTENTOS, VENTANA_S = 5, 300
_fallos: dict[str, list[float]] = {}   # correo -> instantes de intentos fallidos (en memoria)


class DemasiadosIntentos(Exception):
    pass


class CorreoYaExiste(ValueError):
    pass


def autenticar(s: Session, correo: str, clave: str) -> tuple[str, Usuario] | None:
    """Devuelve (token, usuario) o None. Bloquea 5 minutos tras 5 intentos fallidos del mismo correo."""
    clave_id = correo.strip().lower()
    ahora = time.monotonic()
    recientes = [t for t in _fallos.get(clave_id, []) if ahora - t < VENTANA_S]
    if len(recientes) >= MAX_INTENTOS:
        raise DemasiadosIntentos()
    u = repo.por_correo(s, clave_id)
    if verificar_clave(clave, u.clave_hash if u else None) and u and u.activo:
        _fallos.pop(clave_id, None)
        return crear_token(u.id, u.rol), u
    _fallos[clave_id] = recientes + [ahora]
    return None


def crear_usuario(s: Session, nombre: str, correo: str, rol: str, clave: str) -> Usuario:
    """Escribe en `usuario` (INSERT). Quien llama abre la transacción."""
    if repo.por_correo(s, correo):
        raise CorreoYaExiste(correo)
    return repo.crear(s, nombre, correo, rol, hash_clave(clave))
