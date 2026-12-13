"""Configuración común de las pruebas.

Las pruebas de este paquete NO tocan la base de datos. Usan variables de entorno propias para no depender de backend/.env.
"""
import os
from datetime import date, timedelta

os.environ.setdefault("POSTGRES_PASSWORD", "clave-solo-para-pruebas")
os.environ.setdefault("JWT_SECRET", "secreto-solo-para-pruebas-0123456789-0123456789")

import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from scripts import calendario as cal, sintetico  # noqa: E402


def dias_sinteticos(desde: date, hasta: date) -> pd.DataFrame:
    """Tabla `dias` como la que arma el repositorio de calendario."""
    filas = []
    for d in cal.rango(desde, hasta):
        ev = cal.evento(d)
        filas.append({"fecha": pd.Timestamp(d), "nombre_festivo": cal.nombre_festivo(d), "periodo": cal.periodo(d),
                      "efecto_evento": ev[1] if ev else 0.0, "nombre_evento": ev[0] if ev else None})
    return pd.DataFrame(filas)


@pytest.fixture(scope="session")
def datos_demo():
    """Ventas, clima y calendario sintéticos de ~10 meses (solo para probar el código)."""
    desde, hasta = date(2025, 2, 3), date(2025, 11, 29)
    return sintetico.ventas(desde, hasta), sintetico.clima(desde, hasta), dias_sinteticos(desde, hasta + timedelta(days=14))
