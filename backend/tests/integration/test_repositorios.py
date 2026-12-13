from datetime import date, timedelta
import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from app.domain.models import ClimaDiario, EventoLocal, Plato, Prediccion, Usuario, VentaDiaria, VersionModelo
from app.repositories import calendario as repo_cal, catalogo as repo_cat, modelos as repo_mod, ventas as repo_ventas
from tests.integration.conftest import ULTIMA

pytestmark = pytest.mark.integracion


def test_ventas_lectura(s, con_datos):
    h = repo_ventas.historia(s)
    assert len(h) == len(con_datos["ventas"]) and set(h.columns) == {"fecha", "plato", "vendidas"}
    assert repo_ventas.ultima_fecha(s) == ULTIMA
    assert repo_ventas.origen_predominante(s) == "sintetico"


def test_origen_pos_si_hay_ventas_reales(s, con_datos):
    s.add(VentaDiaria(fecha=ULTIMA + timedelta(days=1), plato_id="sopa", unidades=3, origen="pos"))
    s.flush()
    assert repo_ventas.origen_predominante(s) == "pos"


def test_calendario_une_festivos_periodos_y_eventos(s, con_datos):
    s.add_all([EventoLocal(fecha=date(2025, 11, 10), nombre="Paro", efecto=-0.3),
               EventoLocal(fecha=date(2025, 11, 10), nombre="Feria", efecto=0.1)])
    s.flush()
    d = repo_cal.dias(s, date(2025, 11, 8), date(2025, 11, 12)).set_index("fecha")
    fila = d.loc["2025-11-10"]
    assert round(fila["efecto_evento"], 2) == -0.2                       # suma de los dos eventos del día
    assert set(fila["nombre_evento"].split(" + ")) == {"Paro", "Feria"}
    assert d.loc["2025-11-11", "efecto_evento"] == 0 or d.loc["2025-11-11", "efecto_evento"] != d.loc["2025-11-11", "efecto_evento"]


def test_catalogo_solo_trae_platos_activos(s, con_datos):
    s.get(Plato, "sopa").activo = False
    s.flush()
    ids = [p.id for p in repo_cat.platos_activos(s)]
    assert "sopa" not in ids and len(ids) == 6


def test_clima_upsert_actualiza_sin_duplicar(s, con_datos):
    f = date(2026, 1, 5)
    assert repo_cal.guardar_clima(s, [{"fecha": f, "lluvia_mm": 1.0, "temp_c": 14.0}], "api") == 1
    assert repo_cal.guardar_clima(s, [{"fecha": f, "lluvia_mm": 9.0, "temp_c": 12.0}], "api") == 1
    filas = s.scalars(select(ClimaDiario).where(ClimaDiario.fecha == f)).all()
    assert len(filas) == 1 and filas[0].lluvia_mm == 9.0 and filas[0].origen == "api"


def test_una_sola_version_activa(s, con_datos):
    v1 = repo_mod.crear_version(s, "Ridge", 100, {"wape_modelo": 0.3}, "sintetico")
    repo_mod.activar(s, v1)
    v2 = repo_mod.crear_version(s, "Bosque", 100, {"wape_modelo": 0.2}, "sintetico")
    repo_mod.activar(s, v2)
    s.flush()
    activas = s.scalars(select(VersionModelo).where(VersionModelo.activa)).all()
    assert [v.id for v in activas] == [v2.id] and repo_mod.version_activa(s).id == v2.id


def test_predicciones_upsert_es_idempotente(s, con_datos):
    v = repo_mod.crear_version(s, "Ridge", 10, {}, "sintetico")
    f = (ULTIMA + timedelta(days=1)).isoformat()
    pred = {f: {"sopa": {"esperado": 10, "bajo": 5, "alto": 15, "sugerido": 12, "razones": []}}}
    repo_mod.guardar_predicciones(s, v.id, pred)
    pred[f]["sopa"]["sugerido"] = 20
    repo_mod.guardar_predicciones(s, v.id, pred)
    filas = s.scalars(select(Prediccion).where(Prediccion.version_id == v.id)).all()
    assert len(filas) == 1 and filas[0].sugerido == 20


@pytest.mark.parametrize("fila", [
    VentaDiaria(fecha=date(2030, 1, 1), plato_id="sopa", unidades=-1),                  # CHECK unidades >= 0
    VentaDiaria(fecha=date(2030, 1, 1), plato_id="no_existe", unidades=1),              # llave foránea
    Usuario(nombre="X", correo="x@x.com", rol="superjefe", clave_hash="h"),             # CHECK rol
])
def test_las_restricciones_de_la_base_rechazan_datos_invalidos(s, con_datos, fila):
    with pytest.raises(IntegrityError):
        with s.begin_nested():
            s.add(fila)
            s.flush()


def test_correo_unico(s):
    s.add(Usuario(nombre="A", correo="a@a.com", rol="administrador", clave_hash="h"))
    s.flush()
    with pytest.raises(IntegrityError):
        with s.begin_nested():
            s.add(Usuario(nombre="B", correo="a@a.com", rol="jefe_cocina", clave_hash="h"))
            s.flush()
