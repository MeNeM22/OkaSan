"""Tarea: una actividad del hogar con estado y responsable opcional."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.domain.errores import (
    EstadoInvalidoError,
    NombreInvalidoError,
    ResponsableInvalidoError,
)
from app.domain.tareas.persona import Persona


class EstadoTarea(StrEnum):
    """Estados posibles de una tarea."""

    PENDIENTE = "pendiente"
    EN_CURSO = "en_curso"
    HECHA = "hecha"


@dataclass(slots=True)
class Tarea:
    """Una tarea mutable: cambia de estado y de responsable sin reemplazarse."""

    _nombre: str
    _estado: EstadoTarea
    _responsable: Persona | None
    _fecha_limite: date | None

    def __post_init__(self) -> None:
        nombre = self._nombre.strip()
        if not nombre:
            raise NombreInvalidoError("El nombre de la tarea no puede estar vacío")
        try:
            estado = EstadoTarea(self._estado)
        except ValueError as exc:
            raise EstadoInvalidoError(f"Estado de tarea desconocido: {self._estado}") from exc

        self._validar_responsable(self._responsable)
        self._nombre = nombre
        self._estado = estado

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        estado: EstadoTarea | str = EstadoTarea.PENDIENTE,
        responsable: Persona | None = None,
        fecha_limite: date | None = None,
    ) -> Tarea:
        """Crea una tarea pendiente por defecto."""
        return cls(nombre, estado, responsable, fecha_limite)

    def get_nombre(self) -> str:
        return self._nombre

    def get_estado(self) -> EstadoTarea:
        return self._estado

    def get_responsable(self) -> Persona | None:
        return self._responsable

    def get_fecha_limite(self) -> date | None:
        return self._fecha_limite

    def cambiar_estado(self, estado: EstadoTarea | str) -> None:
        """Cambia el estado de esta misma tarea."""
        try:
            self._estado = EstadoTarea(estado)
        except ValueError as exc:
            raise EstadoInvalidoError(f"Estado de tarea desconocido: {estado}") from exc

    def asignar_responsable(self, persona: Persona) -> None:
        """Asigna una persona como responsable de la tarea."""
        self._validar_responsable(persona)
        self._responsable = persona

    def quitar_responsable(self) -> None:
        """Deja la tarea sin responsable."""
        self._responsable = None

    @staticmethod
    def _validar_responsable(responsable: Persona | None) -> None:
        if responsable is not None and not isinstance(responsable, Persona):
            raise ResponsableInvalidoError("El responsable debe ser una Persona")
