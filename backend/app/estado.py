"""Estado completo del hogar: lo que se guarda y se carga junto.

No es una clase del dominio: es una foto de los tres agregados que existen hoy
(heladera, freezer y lista de tareas) para poder persistirlos de una sola vez.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.freezer import Freezer
from app.domain.heladera import Heladera
from app.domain.tareas import ListaDeTareas


@dataclass(slots=True)
class Estado:
    """El conjunto de datos del hogar en un momento dado."""

    heladera: Heladera = field(default_factory=Heladera)
    freezer: Freezer = field(default_factory=Freezer)
    tareas: ListaDeTareas = field(default_factory=ListaDeTareas)
