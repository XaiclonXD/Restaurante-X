import pytest
from app.ml.explain import explicar
from app.ml.features import caracteristicas
from app.ml.models import entrenar, predecir

IDS = ["arepa", "carne", "ejecutivo", "hamburguesa", "mute", "pechuga", "sopa"]


@pytest.fixture(scope="module")
def modelo_y_datos(datos_demo):
    df = caracteristicas(*datos_demo)
    return entrenar(df, IDS, "bosque"), df.dropna(subset=["lag28"])


def test_un_festivo_resta_demanda_en_la_explicacion(modelo_y_datos):
    m, df = modelo_y_datos
    fest = df[(df["festivo"] == 1) & (df["plato"] == "ejecutivo")].head(5).reset_index(drop=True)
    assert len(fest) > 0
    razones = explicar(m, fest, IDS, predecir(m, fest, IDS))
    pcts = [x["pct"] for rz in razones for x in rz if x["tipo"] == "festivo"]
    assert pcts and all(p < 0 for p in pcts)


def test_razones_ordenadas_por_peso_y_con_formato(modelo_y_datos):
    m, df = modelo_y_datos
    muestra = df.sample(30, random_state=1).reset_index(drop=True)
    for rz in explicar(m, muestra, IDS, predecir(m, muestra, IDS)):
        pesos = [abs(x["pct"]) for x in rz]
        assert pesos == sorted(pesos, reverse=True)
        assert all(set(x) == {"pct", "texto", "tipo"} for x in rz)
