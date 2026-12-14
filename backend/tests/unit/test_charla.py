import pytest
from app.llm.charla import es_llamada_suelta, respuesta_directa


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
