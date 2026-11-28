"""Reglas de vencimiento compartidas por comidas y tareas."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date


def dias_restantes(fecha: date | None, fecha_actual: date | None = None) -> int | None:
    """Devuelve días hasta la fecha; negativo si ya pasó, None si no hay fecha."""
    if fecha is None:
        return None
    hoy = fecha_actual if fecha_actual is not None else date.today()
    return (fecha - hoy).days


def ordenar_por_vencimiento[T](
    objetos: list[T], obtener_fecha: Callable[[T], date | None]
) -> list[T]:
    """Devuelve una copia con fecha primero y sin fecha al final.

    Entre quienes tienen fecha, gana la más próxima (las vencidas, primero).
    Quienes no tienen fecha conservan su orden original.
    """
    return sorted(
        objetos,
        key=lambda objeto: (
            obtener_fecha(objeto) is None,
            obtener_fecha(objeto) or date.max,
        ),
    )
