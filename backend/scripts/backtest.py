"""Compara ingenuo vs Ridge vs bosque sobre ventas SINTÉTICAS. Uso: python -I -m scripts.backtest (desde backend/)."""
from datetime import date
from app import sintetico
from app.catalogo import PLATOS
from app.forecast import caracteristicas, backtest

desde, hasta = date(2025, 2, 3), date(2026, 11, 29)
v, c = sintetico.ventas(desde, hasta), sintetico.clima(desde, hasta)
df = caracteristicas(v, c)
res = backtest(df, [p["id"] for p in PLATOS], dias_prueba=60)
print("WAPE (menor es mejor) — datos sintéticos, últimos 60 días")
print((res * 100).round(1).to_string())
