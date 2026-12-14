from datetime import date
from app.llm.eventos import interpretar_fecha

HOY = date(2026, 12, 13)


def test_fecha_con_anio():
    assert interpretar_fecha("Paro el 19 de noviembre de 2026", HOY) == date(2026, 11, 19)


def test_fecha_sin_anio_usa_proxima_ocurrencia():
    assert interpretar_fecha("feria el 4 de diciembre", HOY) == date(2027, 12, 4)
    assert interpretar_fecha("feria el 24 de diciembre", HOY) == date(2026, 12, 24)


def test_fecha_invalida_o_ausente():
    assert interpretar_fecha("el 31 de febrero de 2026", HOY) is None
    assert interpretar_fecha("mañana habrá paro", HOY) is None
