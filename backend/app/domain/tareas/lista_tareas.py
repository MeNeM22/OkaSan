"""ListaDeTareas: contenedor de las tareas del hogar."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from app.domain.errores import (
    ObjetoInvalidoError,
    TareaNoEncontradaError,
    TareaYaExisteError,
)
from app.domain.fechas import fecha_o_hoy
from app.domain.nombres import indice_por_nombre, mismo_nombre
from app.domain.tareas.persona import Persona
from app.domain.tareas.tarea import EstadoTarea, Tarea, validar_estado
from app.domain.vencimientos import ordenar_por_vencimiento

DIAS_PARA_PROXIMAS = 7  # ventana de "próximas": hoy y los 7 días siguientes


@dataclass(slots=True)
class ListaDeTareas:
    """Guarda tareas. No permite dos con el mismo nombre."""

    _tareas: list[Tarea] = field(default_factory=list)

    def agregar_tarea(self, tarea: Tarea) -> None:
        """Agrega una tarea o falla si ya existe una con el mismo nombre."""
        if not isinstance(tarea, Tarea):
            raise ObjetoInvalidoError("Solo se pueden agregar tareas")
        if self.get_tarea_por_nombre(tarea.get_nombre()) is not None:
            raise TareaYaExisteError(f"Ya existe la tarea '{tarea.get_nombre()}'")
        self._tareas.append(tarea)

    def get_tareas(self) -> list[Tarea]:
        """Devuelve una copia de la lista para no exponer el estado interno."""
        return list(self._tareas)

    def get_tareas_ordenadas_por_vencimiento(self) -> list[Tarea]:
        """Devuelve una copia ordenada por fecha límite; sin fecha al final."""
        return ordenar_por_vencimiento(self._tareas, lambda tarea: tarea.get_fecha_limite())

    def get_tarea_por_nombre(self, nombre: str) -> Tarea | None:
        """Busca una tarea por nombre, sin importar mayúsculas ni espacios."""
        indice = indice_por_nombre(self._tareas, nombre, Tarea.get_nombre)
        return self._tareas[indice] if indice is not None else None

    def tareas_pendientes(self) -> list[Tarea]:
        """Devuelve las tareas en estado PENDIENTE (no incluye EN_CURSO)."""
        return [tarea for tarea in self._tareas if tarea.get_estado() is EstadoTarea.PENDIENTE]

    def get_tareas_por_estado(self, estado: EstadoTarea | str) -> list[Tarea]:
        """Devuelve las tareas en ese estado; acepta el enum o su texto."""
        estado_validado = validar_estado(estado)
        return [tarea for tarea in self._tareas if tarea.get_estado() is estado_validado]

    def tareas_vencidas(self, fecha_actual: date | None = None) -> list[Tarea]:
        """Devuelve las tareas sin hacer cuya fecha límite ya pasó."""
        return [tarea for tarea in self._tareas if tarea.esta_vencida(fecha_actual)]

    def tareas_proximas(self, fecha_actual: date | None = None) -> list[Tarea]:
        """Devuelve las tareas sin hacer con vencimiento en los próximos días.

        La ventana es `DIAS_PARA_PROXIMAS`: incluye hoy y esa cantidad de días
        hacia adelante. Las tareas vencidas quedan fuera.
        """
        hoy = fecha_o_hoy(fecha_actual)
        limite = hoy + timedelta(days=DIAS_PARA_PROXIMAS)
        return [
            tarea
            for tarea in self._tareas
            if tarea.get_fecha_limite() is not None
            and hoy <= tarea.get_fecha_limite() <= limite
            and tarea.get_estado() is not EstadoTarea.HECHA
        ]

    def get_tareas_por_responsable(self, persona: Persona) -> list[Tarea]:
        """Devuelve las tareas asignadas a una persona, comparando por nombre.

        `Persona` todavía no tiene identificador, así que dos objetos con el
        mismo nombre se consideran la misma persona.
        """
        nombre = persona.get_nombre()
        return [
            tarea
            for tarea in self._tareas
            if tarea.get_responsable() is not None
            and mismo_nombre(tarea.get_responsable().get_nombre(), nombre)
        ]

    def renombrar_tarea(self, nombre: str, nuevo_nombre: str) -> Tarea:
        """Cambia el nombre de una tarea sin permitir dos iguales.

        Cambiar solo mayúsculas o espacios del mismo nombre no cuenta como
        duplicado: la tarea encontrada es la que se está renombrando.
        """
        tarea = self._buscar_tarea_o_fallar(nombre)
        existente = self.get_tarea_por_nombre(nuevo_nombre)
        if existente is not None and existente is not tarea:
            raise TareaYaExisteError(f"Ya existe la tarea '{nuevo_nombre}'")
        tarea.cambiar_nombre(nuevo_nombre)
        return tarea

    def marcar_como_hecha(self, nombre: str) -> Tarea:
        """Marca como hecha la tarea buscada y la devuelve."""
        tarea = self._buscar_tarea_o_fallar(nombre)
        tarea.cambiar_estado(EstadoTarea.HECHA)
        return tarea

    def quitar_tarea(self, nombre: str) -> Tarea:
        """Saca una tarea de la lista y la devuelve."""
        indice = indice_por_nombre(self._tareas, nombre, Tarea.get_nombre)
        if indice is None:
            raise TareaNoEncontradaError(f"No existe la tarea '{nombre}'")
        return self._tareas.pop(indice)

    def _buscar_tarea_o_fallar(self, nombre: str) -> Tarea:
        tarea = self.get_tarea_por_nombre(nombre)
        if tarea is None:
            raise TareaNoEncontradaError(f"No existe la tarea '{nombre}'")
        return tarea
