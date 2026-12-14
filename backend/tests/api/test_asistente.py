"""Rutas del asistente: exigen sesión, usan la conversación del usuario del token y degradan si Ollama cae."""
import pytest
from fastapi.testclient import TestClient
from app.core.db import get_session
from app.core.security import crear_token, hash_clave
from app.domain.models import Usuario
from app.main import app
from app.api.routers import asistente as ruta

U = Usuario(id=7, nombre="Cocina", correo="c@t.local", rol="jefe_cocina", clave_hash=hash_clave("x" * 10), activo=True)


@pytest.fixture()
def cliente(monkeypatch):
    app.dependency_overrides[get_session] = lambda: iter([object()])
    from app.api import deps
    monkeypatch.setattr(deps.repo_usuarios, "por_id", lambda s, uid: U if uid == 7 else None)
    app.state.modelo = object()
    yield TestClient(app)
    app.dependency_overrides.clear()


def h():
    return {"Authorization": f"Bearer {crear_token(U.id, U.rol)}"}


def test_sin_sesion_no_hay_acceso(cliente):
    assert cliente.get("/api/asistente/estado").status_code == 401
    assert cliente.post("/api/asistente/mensaje", json={"texto": "hola"}).status_code == 401


def test_mensaje_usa_el_usuario_de_la_sesion(cliente, monkeypatch):
    visto = {}
    monkeypatch.setattr(ruta.proveedor, "estado", lambda: {"disponible": True, "modelo": "m", "motivo": None})
    monkeypatch.setattr(ruta.servicio, "conversar",
                        lambda s, m, uid, texto: visto.update(uid=uid, texto=texto) or {"respuesta": "ok", "herramientas": ["plan_del_dia"]})
    r = cliente.post("/api/asistente/mensaje", json={"texto": "¿cuánto preparo?", "usuario_id": 1}, headers=h())
    assert r.status_code == 200 and r.json() == {"respuesta": "ok", "herramientas": ["plan_del_dia"]}
    assert visto == {"uid": 7, "texto": "¿cuánto preparo?"}   # el usuario sale del token, no del cuerpo


def test_ollama_caido_responde_503_sin_romper(cliente, monkeypatch):
    monkeypatch.setattr(ruta.proveedor, "estado", lambda: {"disponible": False, "modelo": "m", "motivo": "Ollama no responde"})
    r = cliente.post("/api/asistente/mensaje", json={"texto": "hola"}, headers=h())
    assert r.status_code == 503 and "no está disponible" in r.json()["detail"]


def test_texto_vacio_o_enorme_se_rechaza(cliente):
    assert cliente.post("/api/asistente/mensaje", json={"texto": ""}, headers=h()).status_code == 422
    assert cliente.post("/api/asistente/mensaje", json={"texto": "a" * 1001}, headers=h()).status_code == 422


def test_reiniciar_borra_solo_el_hilo_del_usuario_de_la_sesion(cliente, monkeypatch):
    visto = []
    monkeypatch.setattr(ruta.servicio, "reiniciar", lambda uid: visto.append(uid))
    assert cliente.post("/api/asistente/reiniciar", headers=h()).status_code == 204
    assert visto == [7]
    assert cliente.post("/api/asistente/reiniciar").status_code == 401
