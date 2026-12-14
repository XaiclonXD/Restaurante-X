"""Fábrica del modelo de chat. Solo proveedores locales (Ollama): ningún dato sale del equipo.

El resto del backend pide `obtener_modelo()` y no sabe qué modelo hay detrás; cambiar de modelo
es cambiar LLM_MODELO en backend/.env. Si Ollama no responde se lanza `AsistenteNoDisponible`
y la API debe degradar con elegancia (el plan, las compras y los indicadores no dependen del LLM).
"""
from __future__ import annotations

# Modelo por defecto: llama3.2:3b. qwen3:4b (instalado) se probó y se descartó: en este equipo siempre
# razona antes de responder (ignora think=false) y tarda ~30 s por respuesta frente a ~2 s de llama3.2.

import json
import urllib.error
import urllib.request

from langchain_ollama import ChatOllama

from app.core.config import get_settings


class AsistenteNoDisponible(RuntimeError):
    """Ollama no está corriendo o el modelo configurado no está descargado."""


def _get_json(url: str, timeout: float = 3.0) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as r:  # noqa: S310 (URL local configurada)
        return json.loads(r.read().decode("utf-8"))


def modelos_instalados() -> list[str]:
    """Nombres de los modelos descargados en Ollama (equivale a `ollama list`)."""
    s = get_settings()
    try:
        datos = _get_json(f"{s.ollama_url}/api/tags")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise AsistenteNoDisponible(f"Ollama no responde en {s.ollama_url}") from e
    return [m["name"] for m in datos.get("models", [])]


def estado() -> dict:
    """Estado del asistente para el panel de salud; nunca lanza excepciones."""
    s = get_settings()
    try:
        instalados = modelos_instalados()
    except AsistenteNoDisponible as e:
        return {"disponible": False, "modelo": s.llm_modelo, "motivo": str(e)}
    if s.llm_modelo not in instalados:
        return {"disponible": False, "modelo": s.llm_modelo,
                "motivo": f"El modelo no está descargado (ollama pull {s.llm_modelo})"}
    return {"disponible": True, "modelo": s.llm_modelo, "motivo": None}


def obtener_modelo(**opciones) -> ChatOllama:
    """Modelo de chat listo para usar. `opciones`: temperature, num_predict, etc."""
    s = get_settings()
    if s.llm_proveedor != "ollama":
        raise ValueError(f"Proveedor no soportado: {s.llm_proveedor!r}. Solo se permite 'ollama' (modelo local).")
    e = estado()
    if not e["disponible"]:
        raise AsistenteNoDisponible(e["motivo"])
    opciones.setdefault("temperature", 0)          # respuestas reproducibles
    opciones.setdefault("client_kwargs", {"timeout": s.llm_timeout_s})
    return ChatOllama(model=s.llm_modelo, base_url=s.ollama_url, **opciones)
