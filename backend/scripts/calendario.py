"""Variables de calendario: festivos reales de Colombia, periodos académicos y eventos."""
from datetime import date, timedelta
import holidays

# Periodos académicos de EJEMPLO (no oficiales) de la Universidad de Pamplona.
# Reemplazar por el calendario real desde Administración.
PERIODOS = [
    ("clases", date(2025, 2, 3), date(2025, 5, 30)),
    ("parciales", date(2025, 6, 2), date(2025, 6, 14)),
    ("vacaciones", date(2025, 6, 15), date(2025, 8, 1)),
    ("clases", date(2025, 8, 4), date(2025, 11, 22)),
    ("parciales", date(2025, 11, 24), date(2025, 12, 6)),
    ("vacaciones", date(2025, 12, 7), date(2026, 1, 25)),
    ("clases", date(2026, 1, 26), date(2026, 5, 30)),
    ("parciales", date(2026, 6, 1), date(2026, 6, 13)),
    ("vacaciones", date(2026, 6, 14), date(2026, 7, 31)),
    ("clases", date(2026, 8, 3), date(2026, 12, 6)),
    ("parciales", date(2026, 12, 7), date(2026, 12, 19)),     # exámenes finales: 2 semanas, lunes 7 a sábado 19
    ("vacaciones", date(2026, 12, 20), date(2027, 1, 24)),
]

# Eventos locales: fecha -> (nombre, efecto relativo sobre la demanda)
EVENTOS = {
    date(2026, 11, 19): ("Paro de transporte", -0.30),
    date(2026, 12, 4): ("Feria artesanal", 0.12),
}

_CO = holidays.country_holidays("CO", years=range(2024, 2029))


def es_festivo(d: date) -> bool:
    return d in _CO


def nombre_festivo(d: date):
    return _CO.get(d)


def periodo(d: date) -> str:
    for pid, a, b in PERIODOS:
        if a <= d <= b:
            return pid
    return "clases"


def evento(d: date):
    return EVENTOS.get(d)


def rango(desde: date, hasta: date):
    d = desde
    while d <= hasta:
        yield d
        d += timedelta(days=1)
