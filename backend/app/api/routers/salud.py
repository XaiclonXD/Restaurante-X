from fastapi import APIRouter, Request
from sqlalchemy import text
from app.api.schemas import Salud
from app.core.db import SessionLocal

router = APIRouter(prefix="/api", tags=["salud"])


@router.get("/health", response_model=Salud)
def health(request: Request):
    try:
        with SessionLocal() as s:
            s.execute(text("select 1"))
        bd = True
    except Exception:
        bd = False
    m = getattr(request.app.state, "modelo", None)
    return Salud(ok=bd and m is not None, base_de_datos=bd, modelo_listo=m is not None,
                 datos=m.info["datos"] if m else None)
