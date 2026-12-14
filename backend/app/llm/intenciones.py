"""Enrutador por intención: las preguntas más comunes se resuelven con código, sin pasar por el LLM.

Por qué: el modelo local de 3B falla justo en lo más frecuente (preguntas de seguimiento, agregar varios platos,
interpretar "semana pasada"). Aquí el código reconoce la pregunta, llama al servicio y arma la respuesta, así que
es rápida, exacta y siempre igual. Lo que no reconoce (preguntas abiertas) sigue yendo al agente con herramientas.

Cuatro intenciones: precisión del modelo, compras, ventas pasadas y plan de preparación. Todas de solo lectura.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.llm import rag
from app.llm.eventos import interpretar_fecha
from app.ml.entrenamiento import ModeloEntrenado
from app.repositories import catalogo as repo_cat, ventas as repo_ventas
from app.services import compras as srv_compras, indicadores as srv_ind, plan as srv_plan, ventas as srv_ventas

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def norm(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def fecha_larga(d: date) -> str:
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]}"


def num(x: float, dec: int = 0) -> str:
    """Formato colombiano: 1.234 y 5,85."""
    s = f"{x:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


class Respuesta(dict):
    """{"respuesta": texto, "herramientas": [nombres de herramientas equivalentes]}"""


def _r(texto: str, *tools: str) -> Respuesta:
    return Respuesta(respuesta=texto, herramientas=list(tools))


_PRECISION = re.compile(r"\b(preci\w*|wape|acierta\w*|acert\w*|le fue al modelo|error del modelo|que modelo|cual modelo|que tan bien)\b")
_COMPRAS = re.compile(r"\b(compra\w*|comprar|insumo\w*|ingrediente\w*|mercado)\b")
_VENTAS = re.compile(r"\b(venta\w*|vendi\w*|vendimos|se vendio|vendio|rendimient\w*|desempen\w*|como (nos )?(fue|vamos))\b")
_CLIMA = re.compile(r"\b(clima|lluvia|llover|llueve|lloviendo|temperatura|tiempo (hace|va a hacer)|frio|calor)\b")
# "¿qué plato debería vender?", "¿cuál recomiendas priorizar?": ranking del plan, no una opinión del modelo de lenguaje.
_RECOMIENDA = re.compile(r"\b(que|cual\w*) (plato\w*|menu|comida\w*)\b.*\b(vender|preparar|priorizar|ofrecer|poner|cocinar|conviene|recomiend\w*|deberia\w*|mas)\b"
                         r"|\b(recomiend\w*|priorizar|conviene)\b")
_PLAN = re.compile(r"\b(porcion\w*|prepar\w*|poner|cocinar|cuanto\w* (debo|hay que|tengo que))\b")
# Preguntas de explicación ("cómo se calcula…", "qué significa…") las responde el agente con el manual, no una plantilla.
_EXPLICA = re.compile(r"\b(como (se )?(calcula|funciona|hace|se usa)|que (es|significa|son)|por que|para que|explic\w*)\b")


def _platos_mencionados(t: str, platos) -> list:
    hallados = []
    for p in platos:
        claves = {norm(p.id)} | {w for w in norm(p.nombre).split() if len(w) > 4}
        if any(re.search(rf"\b{re.escape(k)}\b", t) for k in claves):
            hallados.append(p)
    return hallados


def _menciona_dia(t: str, texto: str) -> bool:
    """¿La frase habla de un día pronosticado ("mañana", "el martes", "el 15 de diciembre")?"""
    return bool(re.search(r"\b(manana|pasado manana|" + "|".join(norm(d) for d in DIAS) + r")\b", t) or interpretar_fecha(texto, date.today()))


def _explicacion(s: Session, texto: str) -> Respuesta | None:
    """Preguntas de 'cómo funciona / qué significa': se contestan con el fragmento más cercano del manual (RAG),
    sin LLM, para que no inventen nada ni repitan datos de la conversación. None si no hay nada relacionado."""
    try:
        res = rag.buscar(s, texto, k=1)
    except Exception:  # Ollama caído o RAG sin indexar: que responda el agente
        return None
    if not res:
        return None
    contenido = res[0]["texto"]
    lineas = contenido.split("\n")
    if len(lineas) > 1:   # fragmento de varios términos (glosario): solo la línea que más se parece a la pregunta
        q = {w for w in norm(texto).replace("?", " ").split() if len(w) > 3}
        punt = [len(q & set(norm(l).replace(":", " ").replace(",", " ").split())) for l in lineas]
        if max(punt) > 0:
            contenido = lineas[punt.index(max(punt))]
    return _r(contenido, "buscar_en_documentos")


def _fecha_pedida(t: str, texto: str, primera: date, ultima_dia: date) -> date | None:
    """Fecha explícita ("el 15 de diciembre") o día de la semana ("el martes") dentro de [primera, ultima_dia]."""
    f = interpretar_fecha(texto, primera)
    if f:
        return f
    for i, nombre in enumerate(DIAS):
        if re.search(rf"\b{norm(nombre)}\b", t):
            for k in range((ultima_dia - primera).days + 1):
                if (primera + timedelta(days=k)).weekday() == i:
                    return primera + timedelta(days=k)
    return None


def _rango_pasado(t: str, texto: str, ultima: date) -> tuple[date, date, str]:
    """Rango de ventas pedido. "Ayer" y "hoy" se anclan al último día con ventas registradas."""
    m = re.search(r"ultimos? (\d{1,2}) dias", t)
    if m:
        n = max(1, min(int(m.group(1)), 31))
        return ultima - timedelta(days=n - 1), ultima, f"los últimos {n} días"
    f = interpretar_fecha(texto, ultima)
    if f and f <= ultima:
        return f, f, fecha_larga(f)
    for i, nombre in enumerate(DIAS):        # "el lunes" = el último lunes con ventas
        if re.search(rf"\b{norm(nombre)}\b", t):
            d = ultima - timedelta(days=(ultima.weekday() - i) % 7)
            return d, d, fecha_larga(d)
    if re.search(r"\b(ayer|hoy|ultimo dia)\b", t):
        return ultima, ultima, f"{fecha_larga(ultima)} (último día con ventas)"
    if re.search(r"\b(mes|30 dias|ultimo mes)\b", t):
        return ultima - timedelta(days=29), ultima, "los últimos 30 días"
    return ultima - timedelta(days=6), ultima, "los últimos 7 días"


def responder(s: Session, m: ModeloEntrenado, texto: str) -> Respuesta | None:
    """Respuesta lista para mostrar, o None si la pregunta debe resolverla el agente."""
    t = norm(texto)
    if len(t) > 300:
        return None
    if _EXPLICA.search(t):
        return _explicacion(s, texto)
    ultima = repo_ventas.ultima_fecha(s)
    if ultima is None:
        return None
    platos = repo_cat.platos_activos(s)
    nombres = {p.id: p.nombre for p in platos}
    mencionados = _platos_mencionados(t, platos)

    if _PRECISION.search(t) and not _VENTAS.search(t):
        return _precision(s, m, ultima)
    if _CLIMA.search(t) and not _VENTAS.search(t):
        return _clima(s, m, t, texto, ultima)
    if _RECOMIENDA.search(t) and not _VENTAS.search(t) and not _COMPRAS.search(t):
        return _recomienda(s, m, t, texto, ultima, nombres)
    if _COMPRAS.search(t):
        return _compras(s, m, t, texto, ultima)
    if _VENTAS.search(t):
        return _ventas(s, t, texto, ultima, mencionados)
    if _PLAN.search(t) or (mencionados and _menciona_dia(t, texto)):
        return _plan(s, m, t, texto, ultima, mencionados, nombres)
    return None


def _precision(s, m, ultima) -> Respuesta:
    i = m.info
    lineas = [f"El modelo que predice la demanda es {i['algoritmo']}, entrenado con {i['entrenado_con_dias']} días de ventas.",
              f"En una prueba con los últimos 60 días se equivocó {num(i['wape_modelo'] * 100, 1)} % en promedio (WAPE); "
              f"repetir lo vendido la semana anterior se equivoca {num(i['wape_ingenuo'] * 100, 1)} %."]
    real = srv_ind.modelo_vs_realidad(s, ultima - timedelta(days=27), ultima)
    if real["dias"] and real["wape_modelo"] is not None:
        a, b = (fecha_larga(date.fromisoformat(real["dias"][i]["fecha"])) for i in (0, -1))
        ing = f" y el método ingenuo {num(real['wape_ingenuo'] * 100, 1)} %" if real["wape_ingenuo"] is not None else ""
        lineas.append(f"Con ventas que ya ocurrieron ({len(real['dias'])} días del {a} al {b}) el modelo se equivocó "
                      f"{num(real['wape_modelo'] * 100, 1)} %{ing}.")
    if i["datos"] != "pos":
        lineas.append("Ojo: las ventas son de demostración (sintéticas), así que esto aún no mide al restaurante real.")
    return _r("\n".join(lineas), "informacion_del_modelo")


_TIPO_CLIMA = {"lluvia": "lluvioso", "llovizna": "con llovizna", "nublado": "nublado"}


def _clima(s, m, t, texto, ultima) -> Respuesta:
    """Clima pronosticado que usa el plan (el mismo que ve el modelo)."""
    primera = ultima + timedelta(days=1)
    fin = ultima + timedelta(days=srv_plan.HORIZONTE_DIAS)
    clima = srv_plan.semana(s, m, primera)["clima"]
    if re.search(r"\b(semana|proximos dias|toda la semana|7 dias)\b", t):
        fechas = sorted(clima)
    else:
        f = _fecha_pedida(t, texto, primera, fin) or primera
        if not (primera <= f <= fin):
            return _r(f"Solo hay pronóstico entre el {fecha_larga(primera)} y el {fecha_larga(fin)}.", "plan_del_dia")
        fechas = [f.isoformat()]
    lineas = ["Clima pronosticado:"] + [
        f"• {fecha_larga(date.fromisoformat(f))}: {_TIPO_CLIMA.get(clima[f]['tipo'], clima[f]['tipo'])}, "
        f"{num(clima[f]['temp'], 1)} °C, {num(clima[f]['lluvia'])} mm de lluvia" for f in fechas]
    if repo_ventas.origen_predominante(s) != "pos":
        lineas.append("(Clima de demostración, no una consulta en vivo.)")
    return _r("\n".join(lineas), "plan_del_dia")


_SEGUIMIENTO = re.compile(r"^(y|pero|entonces|solo|solamente|de todos|de todo|en general|no importa|todos|el total|cualquiera)\b"
                          r"|\b(todos los platos|no importa|en general)\b")
_DIA_O_FECHA = re.compile(r"\b(manana|pasado manana|" + "|".join(norm(d) for d in DIAS) + r"|\d{1,2} de [a-z]+( de \d{4})?)\b")


def completar_seguimiento(texto: str, previa: str | None) -> str | None:
    """Une una frase corta de seguimiento ("de todos los platos", "y de la sopa", "y el martes") con la pregunta
    anterior, para que el enrutador la entienda. Si el seguimiento trae un día nuevo, se quita el de la pregunta previa."""
    t = norm(texto)
    if not previa or len(t) > 70 or not _SEGUIMIENTO.search(t):
        return None
    base = norm(previa)
    if _DIA_O_FECHA.search(t):
        base = _DIA_O_FECHA.sub("", base)
    return f"{base} {texto}"


def _compras(s, m, t, texto, ultima) -> Respuesta:
    primera = ultima + timedelta(days=1)
    fin = ultima + timedelta(days=srv_plan.HORIZONTE_DIAS)
    plan = srv_plan.semana(s, m, primera)
    if re.search(r"\b(semana|7 dias|siete dias)\b", t):
        fechas, etiqueta = [(primera + timedelta(days=i)).isoformat() for i in range(7)], "los 7 días pronosticados"
    else:
        f = _fecha_pedida(t, texto, primera, fin) or primera
        if not (primera <= f <= fin):
            return _r(f"Solo hay pronóstico entre el {fecha_larga(primera)} y el {fecha_larga(fin)}.", "lista_de_compras")
        fechas, etiqueta = [f.isoformat()], fecha_larga(f)
    items = srv_compras.lista_compras(s, plan, fechas)
    lineas = [f"Insumos a comprar para {etiqueta}:"]
    for it in items:
        dec = 0 if it["unidad"] == "und" else 2
        lineas.append(f"• {it['insumo']}: {num(it['cantidad'], dec)} {it['unidad']}")
    return _r("\n".join(lineas), "lista_de_compras")


def _ventas(s, t, texto, ultima, mencionados) -> Respuesta:
    desde, hasta, etiqueta = _rango_pasado(t, texto, ultima)
    r = srv_ventas.resumen(s, desde, hasta)
    if desde != hasta:
        etiqueta += f" (del {desde.day} {MESES[desde.month - 1][:3]} al {hasta.day} {MESES[hasta.month - 1][:3]})"
    if mencionados:
        p = mencionados[0]
        m = srv_ventas.matriz(s, desde, hasta)
        serie = [(f, m["ventas"].get(f, {}).get(p.id)) for f in m["fechas"]]
        total = sum(v for _, v in serie if v is not None)
        lineas = [f"Ventas de {p.nombre} ({etiqueta}): {num(total)} porciones en total."]
        if len(serie) > 1:
            lineas += [f"• {fecha_larga(date.fromisoformat(f))}: {num(v)}" for f, v in serie if v is not None]
        return _r("\n".join(lineas), "ventas_recientes")
    if not r["total"]:
        return _r(f"No hay ventas registradas para {etiqueta}.", "resumen_de_ventas")
    cmp = ""
    if r["total_anterior"]:
        d = (r["total"] / r["total_anterior"] - 1) * 100
        cmp = f", {num(abs(d), 1)} % {'más' if d >= 0 else 'menos'} que el periodo anterior"
    lineas = [f"Ventas de {etiqueta}: {num(r['total'])} porciones{cmp}."]
    lineas += [f"• {p['plato']}: {num(p['unidades'])}" for p in r["platos"]]
    return _r("\n".join(lineas), "resumen_de_ventas")


def _plan(s, m, t, texto, ultima, mencionados, nombres) -> Respuesta:
    primera = ultima + timedelta(days=1)
    fin = ultima + timedelta(days=srv_plan.HORIZONTE_DIAS)
    f = _fecha_pedida(t, texto, primera, fin) or primera
    if not (primera <= f <= fin):
        return _r(f"Solo hay pronóstico entre el {fecha_larga(primera)} y el {fecha_larga(fin)}.", "plan_del_dia")
    dia = srv_plan.semana(s, m, primera)["dias"][f.isoformat()]
    ids = [p.id for p in mencionados] or list(dia)
    lineas = [f"Para el {fecha_larga(f)}, porciones a preparar:"]
    for pid in ids:
        if pid in dia:
            lineas.append(f"• {nombres[pid]}: {num(dia[pid]['sugerido'])} (venta esperada {num(dia[pid]['esperado'])}, rango {num(dia[pid]['bajo'])} a {num(dia[pid]['alto'])})")
    if len(ids) > 1:
        lineas.append(f"Total: {num(sum(dia[p]['sugerido'] for p in ids if p in dia))} porciones.")
    return _r("\n".join(lineas), "plan_del_dia")


def _recomienda(s, m, t, texto, ultima, nombres) -> Respuesta:
    """Platos ordenados por porciones sugeridas para el día pedido, con el motivo principal que ve el modelo."""
    primera = ultima + timedelta(days=1)
    fin = ultima + timedelta(days=srv_plan.HORIZONTE_DIAS)
    f = _fecha_pedida(t, texto, primera, fin) or primera
    if not (primera <= f <= fin):
        return _r(f"Solo hay pronóstico entre el {fecha_larga(primera)} y el {fecha_larga(fin)}.", "plan_del_dia")
    plan = srv_plan.semana(s, m, primera)
    dia = plan["dias"][f.isoformat()]
    orden = sorted(dia, key=lambda k: dia[k]["sugerido"], reverse=True)
    lineas = [f"Para el {fecha_larga(f)}, según el pronóstico, estos son los platos con más demanda esperada:"]
    for i, pid in enumerate(orden, 1):
        d = dia[pid]
        motivo = max(d["razones"], key=lambda r: abs(r["pct"]))["texto"] if d.get("razones") else None
        extra = f" — influye: {motivo[0].lower() + motivo[1:]}" if motivo else ""
        lineas.append(f"{i}. {nombres[pid]}: preparar {num(d['sugerido'])} (venta esperada {num(d['esperado'])}){extra}")
    c = plan["clima"].get(f.isoformat())
    if c:
        lineas.append(f"Clima: {_TIPO_CLIMA.get(c['tipo'], c['tipo'])}, {num(c['temp'], 1)} °C, {num(c['lluvia'])} mm de lluvia.")
    lineas.append("Es una estimación del modelo de predicción, no una garantía de venta.")
    return _r("\n".join(lineas), "plan_del_dia")
