from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import modelo_activo, usuario_actual
from app.api.schemas import EstadoAsistente, MensajeIn, MensajeOut, RespuestaAsistente
from app.core.db import get_session
from app.domain.models import Usuario
from app.llm import proveedor
from app.ml.entrenamiento import ModeloEntrenado
from app.services import asistente as servicio

router = APIRouter(prefix="/api/asistente", tags=["asistente"], dependencies=[Depends(usuario_actual)])


@router.get("/estado", response_model=EstadoAsistente)
def estado():
    """¿Está Ollama corriendo con el modelo descargado? El resto de la app no depende de esto."""
    return proveedor.estado()


@router.get("/historial", response_model=list[MensajeOut])
def historial(u: Usuario = Depends(usuario_actual)):
    try:
        return servicio.historial(u.id)
    except Exception as e:  # la memoria aún no existe o la base no responde
        raise HTTPException(503, "No se pudo leer la conversación.") from e


@router.post("/mensaje", response_model=RespuestaAsistente)
def mensaje(datos: MensajeIn, u: Usuario = Depends(usuario_actual), s: Session = Depends(get_session),
            m: ModeloEntrenado = Depends(modelo_activo)):
    """Una pregunta al asistente. La conversación es del usuario de la sesión (no se elige desde fuera)."""
    e = proveedor.estado()
    if not e["disponible"]:
        raise HTTPException(503, f"El asistente no está disponible: {e['motivo']}")
    try:
        return servicio.conversar(s, m, u.id, datos.texto)
    except Exception as e:
        raise HTTPException(502, "El asistente no pudo responder. Intenta de nuevo.") from e


@router.post("/reiniciar", status_code=204)
def reiniciar(u: Usuario = Depends(usuario_actual)):
    """Empieza una conversación nueva: borra solo el hilo del usuario de la sesión."""
    try:
        servicio.reiniciar(u.id)
    except Exception as e:
        raise HTTPException(503, "No se pudo reiniciar la conversación.") from e
