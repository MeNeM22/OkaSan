"""Persona: alguien que puede ser responsable de una tarea.

Por ahora es solo un nombre validado. No es un usuario del sistema: cuando se
agregue persistencia se le podrá sumar un identificador.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.errores import NombreInvalidoError


@dataclass(slots=True)
class Persona:
    """Una persona del hogar."""

    _nombre: str

    def __post_init__(self) -> None:
        if not isinstance(self._nombre, str):
            raise NombreInvalidoError("El nombre de la persona debe ser texto")
        nombre = self._nombre.strip()
        if not nombre:
            raise NombreInvalidoError("El nombre de la persona no puede estar vacío")
        self._nombre = nombre

    @classmethod
    def crear(cls, *, nombre: str) -> Persona:
        """Crea una persona validando su nombre."""
        return cls(nombre)

    def get_nombre(self) -> str:
        return self._nombre
