"""ListaDeTareas: contenedor de las tareas del hogar."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.errores import TareaNoEncontradaError, TareaYaExisteError
from app.domain.nombres import normalizar_nombre
from app.domain.tareas.persona import Persona
from app.domain.tareas.tarea import EstadoTarea, Tarea


@dataclass(slots=True)
class ListaDeTareas:
    """Guarda tareas. No permite dos con el mismo nombre."""

    _tareas: list[Tarea] = field(default_factory=list)

    def agregar_tarea(self, tarea: Tarea) -> None:
        """Agrega una tarea o falla si ya existe una con el mismo nombre."""
        if self.get_tarea_por_nombre(tarea.get_nombre()) is not None:
            raise TareaYaExisteError(f"Ya existe la tarea '{tarea.get_nombre()}'")
        self._tareas.append(tarea)

    def get_tareas(self) -> list[Tarea]:
        """Devuelve una copia de la lista para no exponer el estado interno."""
        return list(self._tareas)

    def get_tarea_por_nombre(self, nombre: str) -> Tarea | None:
        """Busca una tarea por nombre, sin importar mayúsculas ni espacios."""
        buscado = normalizar_nombre(nombre)
        for tarea in self._tareas:
            if normalizar_nombre(tarea.get_nombre()) == buscado:
                return tarea
        return None

    def tareas_pendientes(self) -> list[Tarea]:
        """Devuelve las tareas en estado PENDIENTE (no incluye EN_CURSO)."""
        return [tarea for tarea in self._tareas if tarea.get_estado() is EstadoTarea.PENDIENTE]

    def get_tareas_por_responsable(self, persona: Persona) -> list[Tarea]:
        """Devuelve las tareas asignadas a una persona, comparando por nombre.

        `Persona` todavía no tiene identificador, así que dos objetos con el
        mismo nombre se consideran la misma persona.
        """
        nombre = normalizar_nombre(persona.get_nombre())
        return [
            tarea
            for tarea in self._tareas
            if tarea.get_responsable() is not None
            and normalizar_nombre(tarea.get_responsable().get_nombre()) == nombre
        ]

    def marcar_como_hecha(self, nombre: str) -> Tarea:
        """Marca como hecha la tarea buscada y la devuelve."""
        tarea = self._buscar_tarea_o_fallar(nombre)
        tarea.cambiar_estado(EstadoTarea.HECHA)
        return tarea

    def quitar_tarea(self, nombre: str) -> Tarea:
        """Saca una tarea de la lista y la devuelve."""
        buscado = normalizar_nombre(nombre)
        for indice, tarea in enumerate(self._tareas):
            if normalizar_nombre(tarea.get_nombre()) == buscado:
                return self._tareas.pop(indice)
        raise TareaNoEncontradaError(f"No existe la tarea '{nombre}'")

    def _buscar_tarea_o_fallar(self, nombre: str) -> Tarea:
        tarea = self.get_tarea_por_nombre(nombre)
        if tarea is None:
            raise TareaNoEncontradaError(f"No existe la tarea '{nombre}'")
        return tarea
