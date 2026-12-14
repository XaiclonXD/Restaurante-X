"""Enrutador por intención con servicios simulados: lo que reconoce responde con exactitud; lo demás va al agente."""
from datetime import date
from types import SimpleNamespace
import pytest
from app.llm import intenciones as it

ULT = date(2026, 12, 13)            # domingo; primer día pronosticado: lunes 14
PLATOS = [SimpleNamespace(id="sopa", nombre="Sopa de pasta"), SimpleNamespace(id="ejecutivo", nombre="Almuerzo ejecutivo")]
M = SimpleNamespace(info={"algoritmo": "Bosque aleatorio (200 árboles)", "entrenado_con_dias": 679, "wape_modelo": 0.1744,
                          "wape_ingenuo": 0.265, "datos": "sintetico"})


def dia(sug_sopa, sug_eje):
    return {"sopa": {"sugerido": sug_sopa, "esperado": sug_sopa - 3, "bajo": 20, "alto": 50},
            "ejecutivo": {"sugerido": sug_eje, "esperado": sug_eje - 4, "bajo": 50, "alto": 80}}


@pytest.fixture(autouse=True)
def simulados(monkeypatch):
    monkeypatch.setattr(it.repo_ventas, "ultima_fecha", lambda s: ULT)
    monkeypatch.setattr(it.repo_cat, "platos_activos", lambda s: PLATOS)
    monkeypatch.setattr(it.srv_plan, "semana", lambda s, m, d: {
        "dias": {"2026-12-14": dia(41, 69), "2026-12-15": dia(30, 60)},
        "clima": {"2026-12-14": {"lluvia": 0, "temp": 16.9, "tipo": "nublado"}, "2026-12-15": {"lluvia": 21, "temp": 14.3, "tipo": "lluvia"}}})
    monkeypatch.setattr(it.repo_ventas, "origen_predominante", lambda s: "sintetico")
    monkeypatch.setattr(it.srv_compras, "lista_compras", lambda s, plan, fechas: [
        {"insumo": "Arroz", "unidad": "kg", "cantidad": 5.85}, {"insumo": "Aguacate", "unidad": "und", "cantidad": 22.0}])
    monkeypatch.setattr(it.srv_ventas, "resumen", lambda s, d, h: {
        "desde": d.isoformat(), "hasta": h.isoformat(), "dias": (h - d).days + 1, "total": 1500, "total_anterior": 1250,
        "platos": [{"plato": "Almuerzo ejecutivo", "unidades": 900, "anterior": 700}, {"plato": "Sopa de pasta", "unidades": 600, "anterior": 550}]})
    monkeypatch.setattr(it.srv_ventas, "matriz", lambda s, d, h: {
        "fechas": ["2026-12-12", "2026-12-13"], "ventas": {"2026-12-12": {"sopa": 20}, "2026-12-13": {"sopa": 25}}})
    monkeypatch.setattr(it.srv_ind, "modelo_vs_realidad", lambda s, d, h: {
        "dias": [{"fecha": "2026-11-30"}, {"fecha": "2026-12-06"}], "wape_modelo": 0.31, "wape_ingenuo": 0.2})


def r(t):
    return it.responder(None, M, t)


def test_plan_de_manana_usa_el_primer_dia_pronosticado():
    x = r("¿Cuántas porciones debo preparar mañana?")
    assert "lunes 14 de diciembre" in x["respuesta"] and "Sopa de pasta: 41" in x["respuesta"] and "Total: 110" in x["respuesta"]
    assert x["herramientas"] == ["plan_del_dia"]


def test_plan_de_un_plato_y_de_un_dia_de_la_semana():
    x = r("y para el martes cuánto debería poner de sopa?")
    assert "martes 15 de diciembre" in x["respuesta"] and "Sopa de pasta: 30" in x["respuesta"] and "ejecutivo" not in x["respuesta"].lower()


def test_fuera_de_horizonte_lo_dice():
    assert "Solo hay pronóstico entre" in r("¿cuántas porciones preparar el 3 de enero de 2027?")["respuesta"]


def test_compras_de_manana_y_de_la_semana():
    x = r("¿Qué insumos compro para mañana?")
    assert "Arroz: 5,85 kg" in x["respuesta"] and "Aguacate: 22 und" in x["respuesta"] and x["herramientas"] == ["lista_de_compras"]
    assert "7 días pronosticados" in r("lista de compras de la semana")["respuesta"]


def test_ventas_de_la_semana_pasada_suma_todos_los_platos():
    x = r("¿Cómo fueron las ventas de la semana pasada?")
    assert "los últimos 7 días (del 7 dic al 13 dic)" in x["respuesta"] and "1.500 porciones" in x["respuesta"] and "20,0 % más" in x["respuesta"]
    assert "Almuerzo ejecutivo: 900" in x["respuesta"] and x["herramientas"] == ["resumen_de_ventas"]


def test_ventas_de_ayer_y_de_un_plato():
    assert "último día con ventas" in r("¿cuánto vendimos ayer?")["respuesta"]
    x = r("ventas de la sopa los últimos 2 días")
    assert "Sopa de pasta" in x["respuesta"] and "45 porciones" in x["respuesta"]


def test_precision_compara_con_lo_ya_ocurrido():
    x = r("¿Qué tan preciso es el modelo?")["respuesta"]
    assert "17,4 %" in x and "26,5 %" in x and "31,0 %" in x and "demostración" in x


def test_seguimiento_con_plato_y_dia_es_plan():
    x = r("¿y para el martes de sopa?")
    assert x and x["herramientas"] == ["plan_del_dia"] and "Sopa de pasta" in x["respuesta"] and "ejecutivo" not in x["respuesta"].lower()


def test_explicaciones_se_responden_con_el_manual(monkeypatch):
    monkeypatch.setattr(it.rag, "buscar", lambda s, q, k=1: [{"fuente": "manual", "referencia": "Glosario", "texto":
        "Glosario: WAPE: siglas de Weighted Absolute Percentage Error.\nMétodo ingenuo: repetir la semana pasada.\nDatos sintéticos: inventados."}])
    x = r("¿qué significa WAPE?")
    assert x["herramientas"] == ["buscar_en_documentos"] and x["respuesta"].startswith("Glosario: WAPE")


def test_explicacion_sin_resultados_va_al_agente(monkeypatch):
    monkeypatch.setattr(it.rag, "buscar", lambda s, q, k=1: [])
    assert r("¿cómo se calcula la lista de compras?") is None
    monkeypatch.setattr(it.rag, "buscar", lambda s, q, k=1: 1 / 0)      # RAG caído
    assert r("¿por qué sugiere tantas porciones?") is None


@pytest.mark.parametrize("t", ["dime un chiste", "¿y de carne asada?", "a" * 400])
def test_lo_que_no_reconoce_va_al_agente(t):
    assert r(t) is None


def test_clima_responde_con_el_clima_del_plan():
    x = r("¿cómo está el clima?")
    assert "lunes 14 de diciembre: nublado, 16,9 °C, 0 mm" in x["respuesta"] and "demostración" in x["respuesta"] and x["herramientas"] == ["plan_del_dia"]
    y = r("¿va a llover el martes?")["respuesta"]
    assert "martes 15 de diciembre: lluvioso, 14,3 °C, 21 mm" in y
    assert y.count("•") == 1 and r("clima de toda la semana")["respuesta"].count("•") == 2


def test_rendimiento_del_lunes_es_el_ultimo_lunes_con_ventas():
    x = r("¿cómo ves el rendimiento del lunes?")
    assert x["herramientas"] == ["resumen_de_ventas"] and "lunes 7 de diciembre" in x["respuesta"]
    assert "domingo 13 de diciembre" in r("¿cómo nos fue el domingo?")["respuesta"]


def test_seguimientos_se_unen_con_la_pregunta_anterior():
    previa = "¿cómo ves el rendimiento del lunes?"
    unida = it.completar_seguimiento("de todos los platos no importa", previa)
    assert unida and r(unida)["herramientas"] == ["resumen_de_ventas"]
    # el seguimiento con un día nuevo reemplaza el de la pregunta previa
    u2 = it.completar_seguimiento("y el martes", "¿cuántas porciones debo preparar el lunes?")
    assert "lunes" not in u2 and "martes 15 de diciembre" in r(u2)["respuesta"]
    # no es seguimiento: no se une
    assert it.completar_seguimiento("¿cuántas porciones de sopa mañana?", previa) is None
    assert it.completar_seguimiento("y el martes", None) is None


def test_recomendacion_de_platos_usa_el_ranking_del_plan():
    for q in ("teniendo en cuenta eso ¿qué plato debería vender?", "¿qué plato me recomiendas priorizar?"):
        x = r(q)
        assert x["herramientas"] == ["plan_del_dia"] and "lunes 14 de diciembre" in x["respuesta"]
        assert x["respuesta"].index("1.") < x["respuesta"].index("2.") and "estimación" in x["respuesta"]
    # las preguntas de ventas y compras no se desvían
    assert r("¿qué plato se vendió más ayer?")["herramientas"] == ["resumen_de_ventas"]
