"""Fechas escritas como se dicen en casa: hoy, mañana, "vie 11 dic".

Las tarjetas de tareas mostraban la fecha en formato AAAA-MM-DD y, al lado,
otra etiqueta con los días que faltaban. Acá se arma un solo texto corto.
"""

from __future__ import annotations

from datetime import date

from app.domain.fechas import fecha_o_hoy
from app.domain.vencimientos import dias_restantes

MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")


def fecha_limite_legible(fecha: date | None, hoy: date | None = None) -> str:
    """Devuelve la fecha en pocas palabras; "Sin fecha" si no hay."""
    if fecha is None:
        return "Sin fecha"

    dias = dias_restantes(fecha, hoy)
    if dias == 0:
        return "Hoy"
    if dias == 1:
        return "Mañana"
    if dias == -1:
        return "Ayer"

    hoy = fecha_o_hoy(hoy)
    dia_y_mes = f"{fecha.day} {MESES[fecha.month - 1]}"
    # Dentro de la semana el día de la semana ubica mejor que la fecha sola.
    if 1 < dias < 7:
        return f"{DIAS[fecha.weekday()]} {dia_y_mes}"
    if fecha.year != hoy.year:
        return f"{dia_y_mes} {fecha.year}"
    return dia_y_mes
