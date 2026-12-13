"""Servicio del plan con los repositorios sustituidos por datos en memoria (sin base de datos)."""
from datetime import date, timedelta
import pytest
from types import SimpleNamespace
from app.ml.entrenamiento import entrenar_bundle
from app.ml.features import caracteristicas
from app.services import plan as srv

IDS = ["arepa", "carne", "ejecutivo", "hamburguesa", "mute", "pechuga", "sopa"]
ULTIMA = date(2025, 11, 29)


@pytest.fixture()
def servicio(datos_demo, monkeypatch):
    ventas, clima, dias = datos_demo
    clima = clima.assign()  # clima solo hasta la última venta; el resto se completa con el promedio del mes
    platos = [SimpleNamespace(id=i, margen_k=1.0) for i in IDS]
    monkeypatch.setattr(srv.repo_ventas, "historia", lambda s: ventas.rename(columns={"vendidas": "vendidas"}))
    monkeypatch.setattr(srv.repo_ventas, "ultima_fecha", lambda s: ULTIMA)
    monkeypatch.setattr(srv.repo_cal, "clima", lambda s, a, b: clima)
    monkeypatch.setattr(srv.repo_cal, "dias", lambda s, a, b: dias)
    monkeypatch.setattr(srv.repo_cat, "platos_activos", lambda s: platos)
    modelo = entrenar_bundle(caracteristicas(ventas, clima, dias), IDS, "sintetico", dias_prueba=30)
    return modelo


def test_semana_devuelve_7_dias_por_plato(servicio):
    r = srv.semana(None, servicio, ULTIMA + timedelta(days=1))
    assert len(r["dias"]) == 7
    for por_plato in r["dias"].values():
        assert set(por_plato) == set(IDS)
        for p in por_plato.values():
            assert p["bajo"] <= p["esperado"] <= p["alto"]
            assert p["sugerido"] >= 0
    assert set(r["clima"]) == set(r["dias"])
    assert r["info"]["datos"] == "sintetico"


@pytest.mark.parametrize("desde", [date(2025, 11, 29), date(2025, 12, 20), date(2025, 1, 1)])
def test_fuera_de_horizonte(servicio, desde):
    with pytest.raises(srv.FueraDeHorizonte):
        srv.semana(None, servicio, desde)


def test_el_margen_de_seguridad_sube_las_porciones(servicio, monkeypatch):
    base = srv.semana(None, servicio, ULTIMA + timedelta(days=1))
    platos_k3 = [SimpleNamespace(id=i, margen_k=3.0) for i in IDS]
    monkeypatch.setattr(srv.repo_cat, "platos_activos", lambda s: platos_k3)
    alto = srv.semana(None, servicio, ULTIMA + timedelta(days=1))
    f = (ULTIMA + timedelta(days=1)).isoformat()
    assert all(alto["dias"][f][i]["sugerido"] >= base["dias"][f][i]["sugerido"] for i in IDS)
