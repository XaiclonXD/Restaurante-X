"""Ventas, cierre e indicadores contra PostgreSQL real (solo la base de prueba, dentro de una transacción que se revierte)."""
from datetime import date, timedelta
import pytest
from sqlalchemy import func, select
from app.domain.models import Prediccion, RegistroCierre, VentaDiaria
from app.repositories import modelos as repo_mod
from app.services import cierre as srv_cierre, indicadores as srv_ind, ventas as srv_ventas
from tests.integration.conftest import ULTIMA

pytestmark = pytest.mark.integracion


def test_matriz_de_ventas_coincide_con_la_tabla(s, con_datos):
    m = srv_ventas.matriz(s, ULTIMA - timedelta(days=6), ULTIMA)
    assert len(m["fechas"]) == 7 and len(m["platos"]) == 7 and m["origen"] == "sintetico"
    f = ULTIMA.isoformat()
    esperado = s.scalar(select(func.sum(VentaDiaria.unidades)).where(VentaDiaria.fecha == ULTIMA))
    assert m["totales"][f] == esperado == sum(m["ventas"][f].values())


def test_resumen_suma_por_plato(s, con_datos):
    r = srv_ventas.resumen(s, ULTIMA - timedelta(days=6), ULTIMA)
    esperado = s.scalar(select(func.sum(VentaDiaria.unidades)).where(VentaDiaria.fecha.between(ULTIMA - timedelta(days=6), ULTIMA)))
    assert r["total"] == esperado and sum(p["unidades"] for p in r["platos"]) == esperado


def fila(**kw):
    return {"preparadas": 40, "vendidas": 35, "desechadas": 5, "agotado": False, "nota": None} | kw


def test_cierre_se_guarda_y_se_corrige_sin_duplicar(s, con_datos):
    dia = ULTIMA + timedelta(days=1)
    srv_cierre.guardar(s, dia, {"sopa": fila(), "mute": fila(preparadas=20, vendidas=20, desechadas=0, agotado=True)})
    srv_cierre.guardar(s, dia, {"sopa": fila(vendidas=30, desechadas=10, nota="llovió")})   # corrección del mismo día
    filas = srv_cierre.del_rango(s, dia, dia)[dia.isoformat()]
    assert set(filas) == {"sopa", "mute"} and filas["sopa"]["vendidas"] == 30 and filas["sopa"]["nota"] == "llovió"
    assert filas["mute"]["agotado"] is True
    assert s.scalar(select(func.count()).select_from(RegistroCierre)) == 2


def test_cierre_no_modifica_las_ventas_del_sistema(s, con_datos):
    antes = s.scalar(select(func.count()).select_from(VentaDiaria))
    srv_cierre.guardar(s, ULTIMA + timedelta(days=1), {"sopa": fila()})
    assert s.scalar(select(func.count()).select_from(VentaDiaria)) == antes


def test_cierre_rechaza_plato_desconocido_y_fecha_lejana(s, con_datos):
    with pytest.raises(srv_cierre.CierreInvalido):
        srv_cierre.guardar(s, ULTIMA, {"pizza": fila()})
    with pytest.raises(srv_cierre.CierreInvalido):
        srv_cierre.guardar(s, ULTIMA + timedelta(days=30), {"sopa": fila()})


def test_modelo_vs_realidad_usa_la_version_mas_reciente(s, con_datos):
    dia = ULTIMA - timedelta(days=3)
    v1 = repo_mod.crear_version(s, "A", 100, {}, "sintetico")
    v2 = repo_mod.crear_version(s, "B", 120, {}, "sintetico")
    real = {r.plato_id: r.unidades for r in s.scalars(select(VentaDiaria).where(VentaDiaria.fecha == dia))}
    for v, delta in ((v1, 50), (v2, 0)):                        # v1 muy mal, v2 perfecta
        s.add_all(Prediccion(fecha=dia, plato_id=p, version_id=v.id, esperado=u + delta, bajo=0, alto=0, sugerido=u, razones=[])
                  for p, u in real.items())
    s.flush()
    r = srv_ind.modelo_vs_realidad(s, dia, dia)
    assert r["dias"][0]["version"] == v2.id and r["dias"][0]["wape"] == 0.0
    assert r["dias"][0]["real"] == sum(real.values())
    assert r["wape_ingenuo"] is not None and r["wape_ingenuo"] > 0
