"""Cálculo de indicadores y resúmenes con repositorios simulados."""
from datetime import date
from types import SimpleNamespace
import pytest
from app.services import indicadores as ind, ventas as srv_ventas

D = date(2026, 12, 8)


def test_modelo_vs_realidad_calcula_wape_y_compara_con_ingenuo(monkeypatch):
    reales = [(date(2026, 12, 1), "a", 10), (date(2026, 12, 1), "b", 20),     # semana anterior (para el ingenuo)
              (D, "a", 12), (D, "b", 18)]
    monkeypatch.setattr(ind.repo_ventas, "rango", lambda s, d, h: reales)
    monkeypatch.setattr(ind.repo_mod, "predicciones_rango", lambda s, d, h: [(D, "a", 2, 11.0), (D, "b", 2, 20.0)])
    r = ind.modelo_vs_realidad(None, D, D)
    assert r["dias"] == [{"fecha": "2026-12-08", "version": 2, "real": 30, "predicho": 31, "wape": round(3 / 30, 4), "wape_ingenuo": round(4 / 30, 4)}]
    assert r["wape_modelo"] == round(3 / 30, 4) and r["wape_ingenuo"] == round(4 / 30, 4)


def test_dias_sin_prediccion_o_sin_venta_no_cuentan(monkeypatch):
    monkeypatch.setattr(ind.repo_ventas, "rango", lambda s, d, h: [(D, "a", 12)])
    monkeypatch.setattr(ind.repo_mod, "predicciones_rango", lambda s, d, h: [(D, "b", 1, 5.0)])  # plato sin venta
    r = ind.modelo_vs_realidad(None, D, D)
    assert r["dias"] == [] and r["wape_modelo"] is None


def test_rango_invalido():
    with pytest.raises(srv_ventas.RangoInvalido):
        srv_ventas.validar_rango(date(2026, 12, 9), date(2026, 12, 1))
    with pytest.raises(srv_ventas.RangoInvalido):
        srv_ventas.validar_rango(date(2026, 1, 1), date(2026, 12, 31))


def test_resumen_de_ventas_compara_con_el_periodo_anterior(monkeypatch):
    def rango(s, desde, hasta):
        return [(desde, "a", 10), (desde, "b", 5)] if desde == date(2026, 12, 7) else [(desde, "a", 8), (desde, "b", 9)]
    monkeypatch.setattr(srv_ventas.repo_ventas, "rango", rango)
    monkeypatch.setattr(srv_ventas.repo_cat, "platos_activos", lambda s: [SimpleNamespace(id="a", nombre="A"), SimpleNamespace(id="b", nombre="B")])
    r = srv_ventas.resumen(None, date(2026, 12, 7), date(2026, 12, 13))
    assert r["dias"] == 7 and r["total"] == 15 and r["total_anterior"] == 17
    assert r["platos"][0] == {"plato": "A", "unidades": 10, "anterior": 8}
