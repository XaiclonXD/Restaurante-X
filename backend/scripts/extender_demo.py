"""Extiende los datos de DEMOSTRACIÓN hasta el 13-dic-2026 con un escenario de cambios de tendencia.

Sirve para ver cómo reacciona el modelo cuando las ventas recientes cambian. Todo es sintético
(origen "sintetico"); no son ventas reales.

Corrige también el calendario académico (periodo de cada día): clases hasta el 6-dic, parciales (exámenes finales) del
7 al 19-dic y vacaciones desde el 20-dic. Eso es un UPDATE de la columna `periodo` en los días ya guardados que difieran.

Escenario (dos semanas, 30-nov a 13-dic), sobre lo que el generador ya produce (parciales desde el 7-dic, festivo 8-dic):
  - Hamburguesa clásica: +45 % desde el 7-dic (tendencia al alza, p. ej. una promoción).
  - Sopa de pasta:       -35 % desde el 9-dic (cae la demanda).
  - Mute santandereano:  pico puntual de +90 % el 5-dic (feria); su efecto debería sentirse en el rezago de 7 días.

Uso (desde backend/):
  python -m scripts.extender_demo --dry-run   # NO escribe: valida, muestra el escenario y compara el modelo actual con uno reentrenado
  python -m scripts.extender_demo             # ESCRIBE (INSERT + UPDATE del periodo; no borra nada); pide escribir EXTENDER

Agrega: ventas del 30-nov al 13-dic, y calendario y clima del 14 al 20-dic (para pronosticar la semana siguiente).
Modifica: solo la columna `periodo` de los días de calendario que cambian (se listan antes de escribir).
Después, `python -m scripts.entrenar` registra el modelo nuevo.
"""
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd
from sqlalchemy import func, select, update

from app.core.db import SessionLocal
from app.domain.models import ClimaDiario, DiaCalendario, VentaDiaria
from app.ml.entrenamiento import entrenar_bundle
from app.ml.features import caracteristicas
from app.ml.models import predecir
from app.repositories import calendario as repo_cal, catalogo as repo_cat, ventas as repo_ventas
from app.services import modelos as srv_modelos
from scripts import calendario as cal, sintetico

DESDE = date(2025, 2, 3)               # inicio de la serie original (la misma semilla de clima parte de aquí)
ULTIMA_ESPERADA = date(2026, 11, 29)   # última venta actual
NUEVA_ULTIMA = date(2026, 12, 13)      # última venta tras extender
CAL_HASTA = date(2026, 12, 20)         # calendario y clima para pronosticar 14 al 20-dic


def escenario(d: date, plato: str) -> float:
    if plato == "hamburguesa" and d >= date(2026, 12, 7):
        return 1.45
    if plato == "sopa" and d >= date(2026, 12, 9):
        return 0.65
    if plato == "mute" and d == date(2026, 12, 5):
        return 1.9
    return 1.0


def pronosticar(modelo, ventas: pd.DataFrame, clima: pd.DataFrame, dias: pd.DataFrame) -> pd.DataFrame:
    """Pronóstico en memoria de los 7 días siguientes a la última venta de `ventas`."""
    ultima = ventas["fecha"].max()
    futuro = pd.DataFrame([{"fecha": ultima + pd.Timedelta(days=i + 1), "plato": p, "vendidas": np.nan}
                           for i in range(7) for p in modelo.plato_ids])
    df = caracteristicas(pd.concat([ventas, futuro], ignore_index=True), clima, dias)
    obj = df[df["fecha"] > ultima].reset_index(drop=True)
    obj["pred"] = predecir(modelo.modelo, obj, modelo.plato_ids)
    return obj


def main() -> None:
    dry = "--dry-run" in sys.argv
    with SessionLocal() as s:
        ultima = repo_ventas.ultima_fecha(s)
        if ultima != ULTIMA_ESPERADA:
            raise SystemExit(f"Abortado: la última venta es {ultima}, se esperaba {ULTIMA_ESPERADA}. No se hace nada.")
        cal_max = s.scalar(select(func.max(DiaCalendario.fecha)))
        clima_max = s.scalar(select(func.max(ClimaDiario.fecha)))

        # El clima nuevo debe continuar la serie guardada: se regenera con la misma semilla y se compara con lo que hay.
        clima_total = sintetico.clima(DESDE, CAL_HASTA)
        guardado = repo_cal.clima(s, DESDE, clima_max).set_index("fecha")
        mismo = clima_total.set_index("fecha").loc[guardado.index]
        if not (np.allclose(mismo["lluvia"], guardado["lluvia"]) and np.allclose(mismo["temp"], guardado["temp"])):
            raise SystemExit("Abortado: el clima regenerado no coincide con el guardado. No se hace nada.")

        ventas_nuevas = sintetico.ventas(ULTIMA_ESPERADA + timedelta(days=1), NUEVA_ULTIMA, seed=21,
                                         clima_df=clima_total, ajuste=escenario)
        cal_nuevo = [d for d in cal.rango(cal_max + timedelta(days=1), CAL_HASTA)]
        clima_nuevo = clima_total[clima_total["fecha"] > pd.Timestamp(clima_max)]
        # Corrección del calendario académico: días ya guardados cuyo periodo difiere del calendario vigente.
        guardados = s.execute(select(DiaCalendario.fecha, DiaCalendario.periodo)).all()
        cambios = [(f, viejo, cal.periodo(f)) for f, viejo in guardados if cal.periodo(f) != viejo]
        fuera = [c for c in cambios if not (date(2026, 11, 23) <= c[0] <= NUEVA_ULTIMA)]
        if fuera:
            raise SystemExit(f"Abortado: cambios de periodo inesperados fuera de 23-nov a 13-dic: {fuera[:3]}")
        print(f"Se modificarían {len(cambios)} días de calendario (solo la columna periodo):")
        for viejo, nuevo in sorted({(v, n) for _, v, n in cambios}):
            fs = sorted(f for f, v, n in cambios if (v, n) == (viejo, nuevo))
            print(f"  {viejo} -> {nuevo}: {len(fs)} días ({fs[0]} a {fs[-1]})")
        print()
        print(f"Se agregarían: {len(ventas_nuevas)} ventas (30-nov a 13-dic), {len(cal_nuevo)} días de calendario "
              f"({cal_nuevo[0]} a {cal_nuevo[-1]}) y {len(clima_nuevo)} de clima.\nNo se borra nada; lo único que se modifica es la columna periodo de los días listados arriba.\n")

        # ---- comparación en memoria: modelo actual vs reentrenado con los datos nuevos ----
        ids = [p.id for p in repo_cat.platos_activos(s)]
        h = repo_ventas.historia(s)
        todo = pd.concat([h, ventas_nuevas], ignore_index=True)
        dias_df = repo_cal.dias(s, DESDE, cal_max)
        dias_df["periodo"] = [cal.periodo(f.date()) for f in dias_df["fecha"]]   # con el calendario corregido
        dias_df = pd.concat([dias_df, pd.DataFrame([{"fecha": pd.Timestamp(d), "nombre_festivo": cal.nombre_festivo(d),
                                                     "periodo": cal.periodo(d), "efecto_evento": 0.0, "nombre_evento": None}
                                                    for d in cal_nuevo])], ignore_index=True)
        clima_df = pd.concat([repo_cal.clima(s, DESDE, clima_max), clima_nuevo], ignore_index=True)

        actual = srv_modelos.cargar_activo(s)
        nuevo = entrenar_bundle(caracteristicas(todo, clima_df, dias_df), ids, "sintetico")
        print("Modelo reentrenado:", nuevo.info["algoritmo"], "| WAPE", nuevo.info["wape_modelo"],
              "| candidatos", nuevo.info["wape_candidatos"], "| ingenuo", nuevo.info["wape_ingenuo"], "\n")

        ult7 = todo[todo["fecha"] > pd.Timestamp(NUEVA_ULTIMA) - pd.Timedelta(days=7)].groupby("plato")["vendidas"].mean()
        prev7 = todo[(todo["fecha"] <= pd.Timestamp(NUEVA_ULTIMA) - pd.Timedelta(days=7)) &
                     (todo["fecha"] > pd.Timestamp(NUEVA_ULTIMA) - pd.Timedelta(days=21))].groupby("plato")["vendidas"].mean()
        p_act = pronosticar(actual, todo, clima_df, dias_df).groupby("plato")["pred"].mean()
        p_new = pronosticar(nuevo, todo, clima_df, dias_df).groupby("plato")["pred"].mean()
        print(f"{'plato':12} {'ventas 2 sem. antes':>20} {'ventas últ. 7 días':>19} {'pronóst. modelo actual':>23} {'pronóst. reentrenado':>21}")
        for p in ids:
            print(f"{p:12} {prev7[p]:20.1f} {ult7[p]:19.1f} {p_act[p]:23.1f} {p_new[p]:21.1f}")

        if dry:
            print("\nModo de prueba: no se escribió nada en la base de datos.")
            return
        if input("\nEscriba EXTENDER para insertar estos datos de demostración en la base: ").strip() != "EXTENDER":
            raise SystemExit("Cancelado: no se escribió nada.")
        s.rollback()  # cierra la transacción de lectura
        with s.begin():  # todo o nada
            for f, _, nuevo in cambios:
                s.execute(update(DiaCalendario).where(DiaCalendario.fecha == f).values(periodo=nuevo))
            s.add_all(DiaCalendario(fecha=d, festivo=cal.nombre_festivo(d), periodo=cal.periodo(d)) for d in cal_nuevo)
            s.add_all(ClimaDiario(fecha=r.fecha.date(), lluvia_mm=float(r.lluvia), temp_c=float(r.temp), origen="sintetico")
                      for r in clima_nuevo.itertuples())
            s.add_all(VentaDiaria(fecha=r.fecha.date(), plato_id=r.plato, unidades=int(r.vendidas), origen="sintetico")
                      for r in ventas_nuevas.itertuples())
        print("Datos insertados. Siguiente paso: python -m scripts.entrenar")


if __name__ == "__main__":
    main()
