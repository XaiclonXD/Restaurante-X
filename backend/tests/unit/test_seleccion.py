import pytest
from app.ml.entrenamiento import ALGORITMOS, MARGEN_EMPATE, elegir_algoritmo, entrenar_bundle
from app.ml.features import caracteristicas

IDS = ["arepa", "carne", "ejecutivo", "hamburguesa", "mute", "pechuga", "sopa"]


@pytest.mark.parametrize("ridge,bosque,esperado", [
    (0.180, 0.200, "ridge"),     # Ridge claramente mejor
    (0.250, 0.200, "bosque"),    # el bosque gana con holgura
    (0.203, 0.200, "ridge"),     # empate técnico (< 0,5 puntos): se prefiere el más simple
    (0.206, 0.200, "bosque"),    # justo fuera del margen
])
def test_regla_de_seleccion(ridge, bosque, esperado):
    assert elegir_algoritmo({"ridge": ridge, "bosque": bosque}) == esperado


def test_el_bundle_elige_por_validacion_y_deja_rastro(datos_demo):
    m = entrenar_bundle(caracteristicas(*datos_demo), IDS, "sintetico", dias_prueba=45)
    i = m.info
    assert set(i["wape_candidatos"]) == set(ALGORITMOS)
    assert i["algoritmo_id"] in ALGORITMOS and i["algoritmo"] == ALGORITMOS[i["algoritmo_id"]]
    assert i["wape_modelo"] == i["wape_candidatos"][i["algoritmo_id"]]
    assert i["wape_modelo"] <= min(i["wape_candidatos"].values()) + MARGEN_EMPATE + 1e-9
    assert set(m.error_por_plato) == set(IDS)
