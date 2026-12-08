"""Tarea: una actividad del hogar con estado y responsable opcional."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.domain.errores import (
    EstadoInvalidoError,
    FechaLimiteInvalidaError,
    NombreInvalidoError,
    ResponsableInvalidoError,
)
from app.domain.nombres import validar_texto_no_vacio
from app.domain.tareas.persona import Persona
from app.domain.vencimientos import dias_restantes


class EstadoTarea(StrEnum):
    """Estados posibles de una tarea."""

    PENDIENTE = "pendiente"
    EN_CURSO = "en_curso"
    HECHA = "hecha"


def validar_estado(estado: EstadoTarea | str) -> EstadoTarea:
    """Convierte un estado a `EstadoTarea` o falla con un error de dominio."""
    try:
        return EstadoTarea(estado)
    except ValueError as exc:
        raise EstadoInvalidoError(f"Estado de tarea desconocido: {estado}") from exc


@dataclass(slots=True)
class Tarea:
    """Una tarea mutable: cambia de estado y de responsable sin reemplazarse."""

    _nombre: str
    _estado: EstadoTarea
    _responsable: Persona | None
    _fecha_limite: date | None

    def __post_init__(self) -> None:
        self._nombre = validar_texto_no_vacio(
            self._nombre, NombreInvalidoError, "El nombre de la tarea"
        )
        estado = validar_estado(self._estado)
        if self._fecha_limite is not None and not isinstance(self._fecha_limite, date):
            raise FechaLimiteInvalidaError("La fecha límite debe ser una fecha")

        self._validar_responsable(self._responsable)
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
        self._estado = validar_estado(estado)

    def cambiar_nombre(self, nombre: str) -> None:
        """Cambia el nombre conservando la tarea y su estado."""
        self._nombre = validar_texto_no_vacio(
            nombre, NombreInvalidoError, "El nombre de la tarea"
        )

    def cambiar_fecha_limite(self, fecha_limite: date | None) -> None:
        """Pone o quita la fecha límite de la tarea."""
        if fecha_limite is not None and not isinstance(fecha_limite, date):
            raise FechaLimiteInvalidaError("La fecha límite debe ser una fecha")
        self._fecha_limite = fecha_limite

    def dias_para_vencer(self, fecha_actual: date | None = None) -> int | None:
        """Días que faltan; negativo si ya pasó, None si no tiene fecha."""
        return dias_restantes(self._fecha_limite, fecha_actual)

    def esta_vencida(self, fecha_actual: date | None = None) -> bool:
        """Indica si pasó la fecha límite y la tarea sigue sin hacerse.

        El día del vencimiento cuenta como válido. Una tarea `HECHA` nunca se
        considera vencida, aunque se haya terminado después de la fecha.
        """
        if self._estado is EstadoTarea.HECHA:
            return False
        dias = self.dias_para_vencer(fecha_actual)
        return dias is not None and dias < 0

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
