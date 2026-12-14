from app.llm.rag import MANUAL, fragmentos_manual


def test_manual_se_divide_por_secciones():
    f = dict(fragmentos_manual(MANUAL.read_text(encoding="utf-8")))
    assert {"Plan del día", "Compras", "Indicadores", "Datos sintéticos"} <= set(f)
    assert f["Compras"].startswith("Compras:") and "receta" in f["Compras"]
