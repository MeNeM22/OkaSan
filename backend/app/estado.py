"""Estado completo del hogar: lo que se guarda y se carga junto.

No es una clase del dominio: es una foto de los tres agregados que existen hoy
(heladera, freezer y lista de tareas) para poder persistirlos de una sola vez.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.contenedor_comida import ContenedorComida
from app.domain.errores import ObjetoInvalidoError
from app.domain.freezer import Freezer
from app.domain.heladera import Heladera
from app.domain.medios import NOMBRE_CONTENEDOR_POR_MEDIO
from app.domain.tareas import ListaDeTareas


@dataclass(slots=True)
class Estado:
    """El conjunto de datos del hogar en un momento dado."""

    heladera: Heladera = field(default_factory=Heladera)
    freezer: Freezer = field(default_factory=Freezer)
    tareas: ListaDeTareas = field(default_factory=ListaDeTareas)

    def __post_init__(self) -> None:
        if not isinstance(self.heladera, Heladera) or not isinstance(self.freezer, Freezer):
            raise ObjetoInvalidoError("Los contenedores deben ser una heladera y un freezer")
        if not isinstance(self.tareas, ListaDeTareas):
            raise ObjetoInvalidoError("Las tareas deben ser una ListaDeTareas")

    def contenedores(self) -> dict[str, ContenedorComida]:
        """Devuelve los contenedores indexados por el nombre con que se guardan."""
        return {
            nombre: getattr(self, nombre)
            for nombre in NOMBRE_CONTENEDOR_POR_MEDIO.values()
        }

    def get_contenedor(self, medio: MedioConservacion) -> ContenedorComida:
        """Devuelve la heladera o el freezer según el medio indicado."""
        medio_validado = MedioConservacion(medio)
        nombre = NOMBRE_CONTENEDOR_POR_MEDIO[medio_validado]
        return self.contenedores()[nombre]
