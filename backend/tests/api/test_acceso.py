"""Acceso y roles (RNF-05, RF-12) con la base de datos sustituida por usuarios en memoria."""
import pytest
from fastapi.testclient import TestClient
from app.core.db import get_session
from app.core.security import crear_token, hash_clave
from app.domain.models import Usuario
from app.main import app
from app.services import usuarios as srv_usuarios

CLAVE = "clave-de-prueba-123"
USUARIOS = {
    "admin@t.local": Usuario(id=1, nombre="Admin", correo="admin@t.local", rol="administrador", clave_hash=hash_clave(CLAVE), activo=True),
    "cocina@t.local": Usuario(id=2, nombre="Cocina", correo="cocina@t.local", rol="jefe_cocina", clave_hash=hash_clave(CLAVE), activo=True),
    "baja@t.local": Usuario(id=3, nombre="Baja", correo="baja@t.local", rol="jefe_cocina", clave_hash=hash_clave(CLAVE), activo=False),
}


@pytest.fixture()
def cliente(monkeypatch):
    app.dependency_overrides[get_session] = lambda: iter([object()])
    monkeypatch.setattr(srv_usuarios.repo, "por_correo", lambda s, c: USUARIOS.get(c.strip().lower()))
    from app.api import deps
    monkeypatch.setattr(deps.repo_usuarios, "por_id", lambda s, uid: next((u for u in USUARIOS.values() if u.id == uid), None))
    monkeypatch.setattr("app.api.routers.usuarios.repo.listar", lambda s: list(USUARIOS.values()))
    srv_usuarios._fallos.clear()
    app.state.modelo = None
    yield TestClient(app)          # sin `with`: no corre el arranque que se conecta a la base
    app.dependency_overrides.clear()


def login(c, correo, clave=CLAVE):
    return c.post("/api/auth/login", json={"correo": correo, "clave": clave})


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_correcto_devuelve_token_y_usuario_sin_clave(cliente):
    r = login(cliente, "admin@t.local")
    assert r.status_code == 200
    d = r.json()
    assert d["usuario"]["rol"] == "administrador" and d["token"]
    assert "clave" not in str(d) and "hash" not in str(d)


@pytest.mark.parametrize("correo,clave", [("admin@t.local", "mala"), ("nadie@t.local", CLAVE), ("baja@t.local", CLAVE)])
def test_login_rechazado(cliente, correo, clave):
    assert login(cliente, correo, clave).status_code == 401


def test_bloqueo_tras_cinco_intentos_fallidos(cliente):
    for _ in range(5):
        assert login(cliente, "admin@t.local", "mala").status_code == 401
    assert login(cliente, "admin@t.local", CLAVE).status_code == 429     # ni la clave correcta pasa


@pytest.mark.parametrize("ruta", ["/api/plan/semana?desde=2026-11-30", "/api/usuarios", "/api/auth/yo"])
def test_rutas_protegidas_sin_sesion(cliente, ruta):
    assert cliente.get(ruta).status_code == 401
    assert cliente.get(ruta, headers=auth("abc.def.ghi")).status_code == 401


def test_jefe_de_cocina_no_administra_usuarios(cliente):
    t = login(cliente, "cocina@t.local").json()["token"]
    assert cliente.get("/api/usuarios", headers=auth(t)).status_code == 403
    nuevo = {"nombre": "X Y", "correo": "x@y.com", "rol": "administrador", "clave": "12345678"}
    assert cliente.post("/api/usuarios", json=nuevo, headers=auth(t)).status_code == 403


def test_administrador_lista_usuarios_sin_exponer_claves(cliente):
    t = login(cliente, "admin@t.local").json()["token"]
    r = cliente.get("/api/usuarios", headers=auth(t))
    assert r.status_code == 200 and len(r.json()) == 3
    assert all(set(u) == {"id", "nombre", "correo", "rol", "activo"} for u in r.json())


def test_usuario_desactivado_pierde_acceso_aunque_tenga_token(cliente):
    assert cliente.get("/api/auth/yo", headers=auth(crear_token(3, "jefe_cocina"))).status_code == 401


def test_sin_modelo_el_plan_responde_503(cliente):
    t = login(cliente, "cocina@t.local").json()["token"]
    assert cliente.get("/api/plan/semana?desde=2026-11-30", headers=auth(t)).status_code == 503


def test_crear_usuario_valida_los_datos(cliente):
    t = login(cliente, "admin@t.local").json()["token"]
    malo = {"nombre": "X Y", "correo": "sin-arroba", "rol": "dueño", "clave": "corta"}
    assert cliente.post("/api/usuarios", json=malo, headers=auth(t)).status_code == 422
