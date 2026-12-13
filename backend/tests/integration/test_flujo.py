"""Flujo completo (documento maestro, sección 7): ventas en la base -> modelo -> versión -> predicción -> plan por la API."""
from datetime import timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from app.core.db import get_session
from app.core.security import hash_clave
from app.domain.models import Prediccion, Usuario, VersionModelo
from app.main import app
from app.ml.entrenamiento import entrenar_bundle
from app.repositories import catalogo as repo_cat, ventas as repo_ventas
from app.services import modelos as srv_modelos, plan as srv_plan, usuarios as srv_usuarios
from tests.integration.conftest import ULTIMA

pytestmark = pytest.mark.integracion


@pytest.fixture()
def modelo(s, con_datos):
    ids = [p.id for p in repo_cat.platos_activos(s)]
    return entrenar_bundle(srv_plan.construir_historia(s), ids, repo_ventas.origen_predominante(s), dias_prueba=45)


def test_registrar_version_guarda_ficha_predicciones_y_archivo(s, modelo, tmp_path, monkeypatch):
    monkeypatch.setattr(srv_modelos, "ARTIFACTS", tmp_path)
    vid, n = srv_modelos.registrar(s, modelo)
    assert n == 49
    v = s.get(VersionModelo, vid)
    assert v.activa and v.datos == "sintetico" and "wape_modelo" in v.metricas and "wape_candidatos" in v.metricas
    assert s.scalar(select(func.count()).select_from(Prediccion).where(Prediccion.version_id == vid)) == 49
    assert srv_modelos.ruta_artefacto(vid).exists()
    cargado = srv_modelos.cargar_activo(s)                        # RNF-07: se recupera exactamente esa versión
    assert cargado.version_id == vid and cargado.info["algoritmo"] == modelo.info["algoritmo"]


def test_una_version_sin_activar_se_conserva_en_el_historial(s, modelo, tmp_path, monkeypatch):
    monkeypatch.setattr(srv_modelos, "ARTIFACTS", tmp_path)
    activa, _ = srv_modelos.registrar(s, modelo)
    otra, n = srv_modelos.registrar(s, modelo, activar=False)     # RF-11: se guarda, pero no reemplaza a la activa
    assert n == 0 and srv_modelos.cargar_activo(s).version_id == activa
    assert s.get(VersionModelo, otra).activa is False


def test_si_falla_el_registro_no_queda_archivo_huerfano(s, modelo, tmp_path, monkeypatch):
    monkeypatch.setattr(srv_modelos, "ARTIFACTS", tmp_path)

    def explota(*a, **k):
        raise RuntimeError("falla simulada")

    monkeypatch.setattr(srv_modelos.repo, "guardar_predicciones", explota)
    with pytest.raises(RuntimeError):
        srv_modelos.registrar(s, modelo)
    assert list(tmp_path.glob("*.joblib")) == []


def test_plan_semanal_desde_la_base(s, modelo):
    r = srv_plan.semana(s, modelo, ULTIMA + timedelta(days=1))
    assert len(r["dias"]) == 7 and all(len(v) == 7 for v in r["dias"].values())


def test_clima_faltante_en_la_base_no_rompe_el_plan(s, modelo):
    """La base de prueba no tiene clima para los días futuros: se usa el promedio del mes (RNF-04)."""
    r = srv_plan.semana(s, modelo, ULTIMA + timedelta(days=1))
    assert set(r["clima"]) == set(r["dias"])


@pytest.fixture()
def cliente(s, modelo):
    s.add_all([Usuario(nombre="Admin", correo="admin@t.local", rol="administrador", clave_hash=hash_clave("clave-123456")),
               Usuario(nombre="Cocina", correo="cocina@t.local", rol="jefe_cocina", clave_hash=hash_clave("clave-123456"))])
    s.flush()
    def sesion_de_prueba():
        yield s            # la API usa la sesión transaccional de la prueba, que se revierte al final

    app.dependency_overrides[get_session] = sesion_de_prueba
    app.state.modelo = modelo
    srv_usuarios._fallos.clear()
    yield TestClient(app)
    app.dependency_overrides.clear()
    app.state.modelo = None


def _token(c, correo):
    return c.post("/api/auth/login", json={"correo": correo, "clave": "clave-123456"}).json()["token"]


def _h(t):
    return {"Authorization": f"Bearer {t}"}


def test_api_plan_de_punta_a_punta(cliente):
    t = _token(cliente, "cocina@t.local")
    desde = (ULTIMA + timedelta(days=1)).isoformat()
    r = cliente.get(f"/api/plan/semana?desde={desde}", headers=_h(t))
    assert r.status_code == 200
    d = r.json()
    assert len(d["dias"]) == 7 and d["info"]["datos"] == "sintetico" and d["info"]["wape_modelo"] < d["info"]["wape_ingenuo"]
    assert cliente.get("/api/plan/semana?desde=2030-01-01", headers=_h(t)).status_code == 400


def test_api_admin_crea_usuario_y_este_puede_entrar(cliente):
    t = _token(cliente, "admin@t.local")
    nuevo = {"nombre": "Nuevo Usuario", "correo": "Nuevo@T.local", "rol": "jefe_cocina", "clave": "otra-clave-987"}
    r = cliente.post("/api/usuarios", json=nuevo, headers=_h(t))
    assert r.status_code == 201 and r.json()["correo"] == "nuevo@t.local"            # el correo se normaliza
    assert "clave" not in r.json()
    assert cliente.post("/api/auth/login", json={"correo": "nuevo@t.local", "clave": "otra-clave-987"}).status_code == 200
    assert cliente.post("/api/usuarios", json=nuevo, headers=_h(t)).status_code == 409   # correo repetido
