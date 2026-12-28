"""Lectura y valores por defecto de fechas, compartidos por todas las capas."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

# OkaSan se usa en Argentina: «hoy» no puede depender de la zona del servidor.
ZONA_HORARIA = ZoneInfo("America/Argentina/Buenos_Aires")


def _ahora() -> datetime:
    """Instante actual en UTC. Los tests lo reemplazan para fijar el reloj."""
    return datetime.now(UTC)


def hoy() -> date:
    """La fecha de hoy en Argentina, aunque el servidor esté en UTC."""
    return _ahora().astimezone(ZONA_HORARIA).date()


def fecha_o_hoy(fecha: date | None) -> date:
    """La fecha recibida o, si no hay, hoy en Argentina."""
    return fecha if fecha is not None else hoy()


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
