"""Pronóstico de clima diario de Open-Meteo (RF-05). Solo se envían las coordenadas de la ciudad."""
import json
import urllib.parse
import urllib.request
from datetime import date


class ClimaNoDisponible(RuntimeError):
    """El servicio no respondió; el sistema usa el promedio histórico del mes (RNF-04)."""


def pronostico(latitud: float, longitud: float, dias: int = 7, zona: str = "America/Bogota") -> list[dict]:
    q = urllib.parse.urlencode({"latitude": latitud, "longitude": longitud, "timezone": zona,
                                "daily": "precipitation_sum,temperature_2m_mean", "forecast_days": dias})
    try:
        with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{q}", timeout=15) as r:
            d = json.load(r)["daily"]
        return [{"fecha": date.fromisoformat(f), "lluvia_mm": float(ll or 0), "temp_c": float(t)}
                for f, ll, t in zip(d["time"], d["precipitation_sum"], d["temperature_2m_mean"]) if t is not None]
    except Exception as e:  # red caída, JSON inesperado, tiempo agotado
        raise ClimaNoDisponible(str(e)) from e
