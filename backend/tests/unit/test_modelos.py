import numpy as np
import pytest
from app.ml.features import caracteristicas
from app.ml.models import backtest, entrenar, predecir, wape

IDS = ["arepa", "carne", "ejecutivo", "hamburguesa", "mute", "pechuga", "sopa"]


def test_wape():
    assert wape([10, 10], [10, 10]) == 0
    assert wape([10, 10], [0, 0]) == 1
    assert wape([0, 0], [1, 1]) > 0                          # no divide por cero


@pytest.fixture(scope="module")
def hist(datos_demo):
    return caracteristicas(*datos_demo)


def test_prediccion_tiene_forma_y_no_es_negativa(hist):
    m = entrenar(hist, IDS, "ridge")
    y = predecir(m, hist.dropna(subset=["lag28"]).head(50), IDS)
    assert y.shape == (50,) and (y >= 0).all() and np.isfinite(y).all()


def test_algoritmo_desconocido(hist):
    with pytest.raises(ValueError):
        entrenar(hist, IDS, "magia")


def test_el_modelo_seleccionado_supera_al_pronostico_ingenuo(hist):
    """Criterio de aceptación del plan de pruebas del documento maestro (sección 7).

    OJO: con datos sintéticos esto solo prueba que el código funciona; no mide al restaurante real.
    """
    r = backtest(hist, IDS, dias_prueba=45).loc["TOTAL"]
    assert min(r["ridge"], r["bosque"]) < r["ingenuo"]
