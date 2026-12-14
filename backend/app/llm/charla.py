"""Charla y salidas defectuosas del modelo pequeño (3B).

Probado: ante "como estas?" o "gracias", llama3.2:3b escribe llamadas a herramientas como texto JSON o busca
"hola" en los documentos. Por eso la charla trivial se responde con texto fijo (sin LLM, instantánea y
predecible) y las respuestas que parecen una llamada suelta se detectan para no mostrarlas.
"""
from __future__ import annotations

import re

_SALUDO = re.compile(r"^\W*(hola|holi|buenas|buenos\s+d[ií]as|buen\s+d[ií]a|buenas\s+(tardes|noches)|hey|ey)\W*$", re.I)
_ESTADO = re.compile(r"^\W*((c[oó]mo\s+est[aá]s?|qu[eé]\s+tal|c[oó]mo\s+vas)(\s+t[uú])?)\W*$", re.I)
_GRACIAS = re.compile(r"^\W*(muchas\s+|mil\s+)?gracias(\s+\w+){0,2}\W*$|^\W*(listo|perfecto|ok|vale|genial|excelente)\W*$", re.I)
_AYUDA = re.compile(r"(qu[eé]|que)\s+(puedes|sabes)\s+hacer|en\s+qu[eé]\s+me\s+(puedes\s+)?ayudas?|^\W*ayuda\W*$", re.I)

QUE_PUEDO = ("Puedo ayudarte con:\n"
             "• Cuántas porciones preparar de cada plato en los próximos 7 días.\n"
             "• La lista de compras (insumos y cantidades).\n"
             "• Las ventas recientes de un plato.\n"
             "• Qué tan preciso es el modelo de predicción.\n"
             "• Cómo funciona el sistema (plan, cierre, indicadores…).")


def respuesta_directa(texto: str) -> str | None:
    """Texto fijo para charla trivial; None si la pregunta debe resolverla el asistente."""
    t = texto.strip()
    if len(t) > 60:
        return None
    if _SALUDO.match(t):
        return "¡Hola! Soy el asistente de cocina. Pregúntame por el plan del día, las compras o las ventas."
    if _ESTADO.match(t):
        return "Muy bien, gracias. ¿Qué necesitas saber del plan, las compras o las ventas?"
    if _GRACIAS.match(t):
        return "¡Con gusto! Si necesitas algo más del plan, avísame."
    if _AYUDA.search(t):
        return QUE_PUEDO
    return None


_LLAMADA_SUELTA = re.compile(r'"(name|parameters)"\s*:|\b(plan_del_dia|lista_de_compras|ventas_recientes|'
                             r'informacion_del_modelo|buscar_en_documentos|resumen_de_ventas)\b')

RESPUESTA_FALLIDA = ("No logré responder eso bien. Prueba preguntando por el plan de un día, la lista de compras, "
                     "las ventas de un plato o la precisión del modelo.")


def es_llamada_suelta(texto: str) -> bool:
    """True si la 'respuesta' es una llamada a herramienta escrita como texto en lugar de una respuesta."""
    return bool(_LLAMADA_SUELTA.search(texto))


RESPUESTA_SIN_RESPALDO = ("No pude comprobar esas cifras con el sistema, así que prefiero no mostrártelas. "
                          "Pregunta por el plan de un día, las compras, las ventas de un periodo o el clima pronosticado.")
_NUM = re.compile(r"\d+(?:[.,]\d+)*")


def _valores(texto: str) -> set[float]:
    out = set()
    for tok in _NUM.findall(texto):
        for cand in (tok.replace(".", "").replace(",", "."), tok.replace(",", "")):   # 1.313 y 1,313 → 1313
            try:
                out.add(float(cand))
            except ValueError:
                pass
    return out


def cifras_sin_respaldo(respuesta: str, fuentes: list[str], pregunta: str) -> list[float]:
    """Cifras de la respuesta del LLM que no aparecen en lo que devolvieron las herramientas ni en la pregunta.

    Solo mira números de 32 en adelante y que no sean años: los pequeños son días del mes o conteos triviales.
    Un número inventado o calculado por el modelo (un total, un porcentaje) no figura en ninguna herramienta.
    """
    respaldo = _valores(" ".join(fuentes) + " " + pregunta)
    sueltas = []
    for v in _valores(respuesta):
        if v < 32 or 1900 <= v <= 2100:
            continue
        if not any(abs(v - r) < 0.06 or (r >= 32 and round(v) == round(r) and abs(v - r) < 1) for r in respaldo):
            sueltas.append(v)
    return sorted(sueltas)
