"""Lectura y valores por defecto de fechas, compartidos por todas las capas."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date


def fecha_o_hoy(fecha: date | None) -> date:
    """La fecha recibida o, si no hay, hoy."""
    return fecha if fecha is not None else date.today()


def parsear_fecha_iso(texto: str, fabrica_error: Callable[[str], Exception]) -> date | None:
    """Lee AAAA-MM-DD; un texto vacío significa 'sin fecha'.

    Cada capa define cómo quiere fallar: la web lanza un ValueError para el
    formulario y la persistencia un ErrorDeDatosGuardados.
    """
    if not texto.strip():
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError as exc:
        raise fabrica_error(texto) from exc
