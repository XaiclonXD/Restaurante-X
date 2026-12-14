"""RAG (recuperación de texto) para el asistente: solo texto NO estructurado.

Fuentes: manual de uso, recetas del catálogo y notas libres del cierre del día. Las cifras (ventas,
predicciones, compras) NUNCA se indexan: se piden a las herramientas SQL, que no se equivocan ni caducan.
"""
from __future__ import annotations

import re
from pathlib import Path

from langchain_ollama import OllamaEmbeddings
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.domain.models import DocumentoChunk, Plato, RegistroCierre
from app.repositories import catalogo as repo_cat

MANUAL = Path(__file__).parent / "documentos" / "manual.md"


def _embeddings() -> OllamaEmbeddings:
    s = get_settings()
    return OllamaEmbeddings(model=s.embeddings_modelo, base_url=s.ollama_url)


def fragmentos_manual(texto: str) -> list[tuple[str, str]]:
    """Una sección '## Título' por fragmento: (referencia, contenido)."""
    return [(m.group(1).strip(), f"{m.group(1).strip()}: {m.group(2).strip()}")
            for m in re.finditer(r"^## ([^\n]+)\n(.*?)(?=^## |\Z)", texto, re.M | re.S)]


def construir_fragmentos(s: Session) -> list[tuple[str, str, str]]:
    """(fuente, referencia, contenido) de todo lo indexable. No escribe nada."""
    out = [("manual", ref, txt) for ref, txt in fragmentos_manual(MANUAL.read_text(encoding="utf-8"))]
    nombres = {p.id: p.nombre for p in repo_cat.platos_activos(s)}
    por_plato: dict[str, list[str]] = {}
    for plato_id, _, ins, unidad, qty in repo_cat.recetas(s):
        por_plato.setdefault(plato_id, []).append(f"{ins} {qty:g} {unidad}")
    for plato_id, items in por_plato.items():
        out.append(("receta", plato_id,
                    f"Receta de {nombres[plato_id]} (insumos por porción): " + "; ".join(items) + "."))
    for c in s.scalars(select(RegistroCierre).where(RegistroCierre.nota.is_not(None))):
        if c.nota.strip():
            out.append(("nota_cierre", f"{c.fecha}:{c.plato_id}", f"Nota del cierre del {c.fecha}: {c.nota.strip()}"))
    return out


def indexar(s: Session) -> int:
    """ESCRIBE: reemplaza TODOS los fragmentos de `documento_chunk` por los actuales (tabla propia del RAG).
    Requiere Ollama con el modelo de embeddings descargado. No hace commit: lo decide quien llama."""
    frags = construir_fragmentos(s)
    vectores = _embeddings().embed_documents([c for _, _, c in frags])
    s.execute(delete(DocumentoChunk))
    s.add_all(DocumentoChunk(fuente=f, referencia=r, contenido=c, embedding=v)
              for (f, r, c), v in zip(frags, vectores, strict=True))
    return len(frags)


def buscar(s: Session, consulta: str, k: int = 3, max_distancia: float = 0.35) -> list[dict]:
    """Los `k` fragmentos más cercanos (distancia coseno). Descarta los poco relacionados:
    medido con nomic-embed-text, lo relevante queda por debajo de 0.30 y lo ajeno por encima de 0.45."""
    v = _embeddings().embed_query(consulta)
    d = DocumentoChunk.embedding.cosine_distance(v)
    filas = s.execute(select(DocumentoChunk.fuente, DocumentoChunk.referencia, DocumentoChunk.contenido, d.label("d"))
                      .order_by(d).limit(k)).all()
    return [{"fuente": f, "referencia": r, "texto": c} for f, r, c, dist in filas if dist <= max_distancia]
