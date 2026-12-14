import pytest
from app.llm.charla import cifras_sin_respaldo, es_llamada_suelta, respuesta_directa


@pytest.mark.parametrize("t", ["hola", "Hola!", "como estas?", "¿Cómo estás?", "gracias", "muchas gracias", "buenos días", "qué puedes hacer?", "ok"])
def test_charla_trivial_se_responde_sin_llm(t):
    assert respuesta_directa(t)


@pytest.mark.parametrize("t", ["¿cuántas porciones de sopa mañana?", "hola, ¿qué insumos compro mañana?", "gracias, ¿y para el martes?",
                               "ventas del ejecutivo", "a" * 80])
def test_preguntas_reales_van_al_asistente(t):
    assert respuesta_directa(t) is None


def test_detecta_llamada_a_herramienta_escrita_como_texto():
    assert es_llamada_suelta('Aquí está: {"name":"plan_del_dia","parameters":{"fecha":"2026-11-30"}}')
    assert es_llamada_suelta("Usé plan_del_dia para eso")
    assert not es_llamada_suelta("Debes preparar 34 porciones de arepa rellena.")


def test_cifras_inventadas_se_detectan():
    fuente = '{"total": 112, "total_anterior": 130, "dias": 1}'
    # 112 viene de la herramienta; 1330 y 15 (porcentaje) no
    assert cifras_sin_respaldo("El total fue 112, un descenso del 15 % frente a 1330.", [fuente], "ventas") == [1330.0]
    assert cifras_sin_respaldo("Se vendieron 112 porciones el 13 de diciembre de 2026 (7 días).", [fuente], "ventas") == []


def test_formato_de_miles_y_numeros_de_la_pregunta_no_son_falsos_positivos():
    assert cifras_sin_respaldo("Fueron 1.313 porciones", ['{"total": 1313}'], "") == []
    assert cifras_sin_respaldo("Fueron 1,313 porciones", ['{"total": 1313}'], "") == []
    assert cifras_sin_respaldo("Dijiste 500, correcto.", [], "¿vendimos 500?") == []
    assert cifras_sin_respaldo("Debes preparar 41 porciones", [], "sopa mañana") == [41.0]    # sin herramienta, 41 es inventado
