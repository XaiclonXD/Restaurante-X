"""Salida estructurada (NB02): convierte una frase libre en un evento local PROPUESTO.

Reparto de trabajo, porque el modelo local de 3B es bueno entendiendo el texto y malo con calendarios
(probado: siempre devolvía la fecha de hoy):
  - el LLM extrae nombre y efecto (salida estructurada con Pydantic);
  - la fecha la interpreta código determinista. Si no se entiende, queda en None y el usuario la elige.
Solo propone; guardar el evento en la base de datos es una acción aparte que el usuario confirma.
"""
from __future__ import annotations

import re
from datetime import date

from pydantic import BaseModel, Field

from app.llm.proveedor import obtener_modelo

MESES = {m: i for i, m in enumerate(
    ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
     "noviembre", "diciembre"], start=1)}
MESES["setiembre"] = 9
_FECHA = re.compile(r"\b(\d{1,2})\s+de\s+(" + "|".join(MESES) + r")(?:\s+de(?:l)?\s+(\d{4}))?", re.IGNORECASE)


class _Extraido(BaseModel):
    """Lo que el LLM entiende del texto."""
    nombre: str = Field(description="Nombre corto del evento", max_length=160)
    efecto: float = Field(ge=-0.9, le=1.0, description="Cambio en la demanda: -0.30 baja 30 %, +0.12 sube 12 %")


class EventoPropuesto(BaseModel):
    """Evento local que cambia la demanda (paro, feria, partido…). `fecha` None = el usuario debe elegirla."""
    fecha: date | None
    nombre: str
    efecto: float


def interpretar_fecha(texto: str, hoy: date) -> date | None:
    """'19 de noviembre de 2026' -> 2026-11-19. Sin año, usa la próxima ocurrencia desde `hoy`."""
    m = _FECHA.search(texto)
    if not m:
        return None
    dia, mes, anio = int(m.group(1)), MESES[m.group(2).lower()], m.group(3)
    try:
        if anio:
            return date(int(anio), mes, dia)
        f = date(hoy.year, mes, dia)
        return f if f >= hoy else date(hoy.year + 1, mes, dia)
    except ValueError:
        return None


EJEMPLOS = """Ejemplos:
Nota: "El sábado 5 de septiembre hay feria en la plaza, creemos que vendemos 15% más"
-> nombre="Feria en la plaza", efecto=0.15
Nota: "Cierran la vía el 2 de marzo por obras, esperamos 20% menos clientes"
-> nombre="Cierre de vía por obras", efecto=-0.20"""


def proponer_evento(texto: str, hoy: date | None = None) -> EventoPropuesto:
    """El resultado es una PROPUESTA: la interfaz la muestra editable y el usuario decide si se guarda."""
    hoy = hoy or date.today()
    m = obtener_modelo().with_structured_output(_Extraido)
    r = m.invoke("Extrae el evento local de la nota. 'baja', 'menos' o 'cae' => efecto negativo; "
                 f"'sube' o 'más' => positivo.\n\n{EJEMPLOS}\n\nNota: \"{texto}\"")
    return EventoPropuesto(fecha=interpretar_fecha(texto, hoy), nombre=r.nombre, efecto=r.efecto)
