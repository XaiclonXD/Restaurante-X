"""Rutas de ventas, cierre e indicadores: exigen sesión, validan y delegan en los servicios (sin base de datos)."""
from datetime import date
import pytest
from fastapi.testclient import TestClient
from app.api.deps import usuario_actual
from app.api.routers import cierre as r_cierre, indicadores as r_ind, ventas as r_ventas
from app.core.db import get_session
from app.core.security import hash_clave
from app.domain.models import Usuario
from app.main import app

U = Usuario(id=7, nombre="Cocina", correo="c@t.local", rol="jefe_cocina", clave_hash=hash_clave("x" * 10), activo=True)


class Sesion:
    commits = rollbacks = 0
    def commit(self): Sesion.commits += 1
    def rollback(self): Sesion.rollbacks += 1


@pytest.fixture()
def cliente():
    Sesion.commits = Sesion.rollbacks = 0
    app.dependency_overrides[get_session] = lambda: Sesion()
    app.dependency_overrides[usuario_actual] = lambda: U
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_sin_sesion_no_hay_acceso():
    c = TestClient(app)
    for ruta in ("/api/ventas", "/api/indicadores/modelo", "/api/cierre?desde=2026-12-01&hasta=2026-12-02"):
        assert c.get(ruta).status_code == 401
    assert c.post("/api/cierre", json={}).status_code == 401


def test_ventas_rango_invalido_es_400(cliente, monkeypatch):
    monkeypatch.setattr(r_ventas.repo_ventas, "ultima_fecha", lambda s: date(2026, 12, 13))
    r = cliente.get("/api/ventas?desde=2026-12-10&hasta=2026-12-01")
    assert r.status_code == 400 and "anterior" in r.json()["detail"]
    assert cliente.get("/api/ventas?desde=2026-01-01&hasta=2026-12-01").status_code == 400   # más de 92 días


def test_ventas_sin_datos_es_404(cliente, monkeypatch):
    monkeypatch.setattr(r_ventas.repo_ventas, "ultima_fecha", lambda s: None)
    assert cliente.get("/api/ventas").status_code == 404


def fila(**kw):
    return {"preparadas": 40, "vendidas": 35, "desechadas": 5, "agotado": False} | kw


def test_cierre_valido_se_guarda_y_confirma(cliente, monkeypatch):
    visto = {}
    monkeypatch.setattr(r_cierre.servicio, "guardar", lambda s, f, filas: visto.update(f=f, filas=filas) or len(filas))
    r = cliente.post("/api/cierre", json={"fecha": "2026-12-13", "platos": {"sopa": fila(nota="se acabó a las 2")}})
    assert r.status_code == 204 and Sesion.commits == 1
    assert visto["f"] == date(2026, 12, 13) and visto["filas"]["sopa"]["vendidas"] == 35


@pytest.mark.parametrize("mala", [fila(vendidas=41), fila(desechadas=6), fila(preparadas=-1), fila(nota="x" * 501)])
def test_cierre_incoherente_se_rechaza_sin_tocar_la_base(cliente, monkeypatch, mala):
    monkeypatch.setattr(r_cierre.servicio, "guardar", lambda *a: pytest.fail("no debe guardar"))
    assert cliente.post("/api/cierre", json={"fecha": "2026-12-13", "platos": {"sopa": mala}}).status_code == 422


def test_cierre_con_plato_desconocido_es_400_y_revierte(cliente, monkeypatch):
    def falla(*a): raise r_cierre.servicio.CierreInvalido("Platos desconocidos: pizza")
    monkeypatch.setattr(r_cierre.servicio, "guardar", falla)
    r = cliente.post("/api/cierre", json={"fecha": "2026-12-13", "platos": {"pizza": fila()}})
    assert r.status_code == 400 and Sesion.rollbacks == 1 and Sesion.commits == 0


def test_cierre_sin_platos_se_rechaza(cliente):
    assert cliente.post("/api/cierre", json={"fecha": "2026-12-13", "platos": {}}).status_code == 422
