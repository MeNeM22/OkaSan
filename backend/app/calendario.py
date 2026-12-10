"""Nombres de días y meses en español, compartidos por la web y la voz.

La web los usa para mostrar "vie 11 dic"; la voz, para entender "el viernes" o
"el 10 de diciembre". Un solo lugar evita que las dos listas se desincronicen.
"""

from __future__ import annotations

import unicodedata

DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")

DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES_COMPLETOS = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)


def _clave(texto: str) -> str:
    """Minúsculas y sin tildes: la forma en la que llega el texto dictado."""
    sin_tildes = "".join(
        letra
        for letra in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(letra) != "Mn"
    )
    return sin_tildes.strip()


def _indices(nombres: tuple[str, ...], cortos: tuple[str, ...], *, desde: int) -> dict[str, int]:
    """Arma un índice nombre → número aceptando nombres completos y cortos."""
    indice = {
        _clave(nombre): posicion + desde for posicion, nombre in enumerate(nombres)
    }
    for posicion, corto in enumerate(cortos):
        indice.setdefault(_clave(corto), posicion + desde)
    return indice


DIAS_POR_NOMBRE = _indices(DIAS_SEMANA, DIAS, desde=0)
MESES_POR_NOMBRE = _indices(MESES_COMPLETOS, MESES, desde=1)


def dia_de_semana(palabra: str) -> int | None:
    """Número de día de la semana (0 es lunes), o None si no es un día."""
    return DIAS_POR_NOMBRE.get(_clave(palabra))


def mes_de(palabra: str) -> int | None:
    """Número de mes (1 a 12), o None si no es un mes."""
    return MESES_POR_NOMBRE.get(_clave(palabra))
