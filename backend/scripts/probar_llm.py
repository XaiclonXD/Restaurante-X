"""Prueba de conexión y velocidad del modelo local. No toca la base de datos.

    python -m scripts.probar_llm
"""
import time

from app.llm.proveedor import AsistenteNoDisponible, estado, obtener_modelo


def main() -> None:
    print("Estado:", estado())
    try:
        m = obtener_modelo(num_predict=80)
    except AsistenteNoDisponible as e:
        raise SystemExit(f"Asistente no disponible: {e}")
    for i in (1, 2):  # la 1.ª incluye la carga del modelo en memoria; la 2.ª es la velocidad real
        t = time.perf_counter()
        r = m.invoke("En una frase: ¿para qué sirve pronosticar la demanda de platos en un restaurante?")
        print(f"[{i}] {time.perf_counter() - t:.1f} s -> {r.content.strip()}")


if __name__ == "__main__":
    main()
