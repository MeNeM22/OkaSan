"""Persona: alguien que puede ser responsable de una tarea.

Por ahora es solo un nombre validado. No es un usuario del sistema: cuando se
agregue persistencia se le podrá sumar un identificador.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.errores import NombreInvalidoError
from app.domain.nombres import validar_texto_no_vacio


@dataclass(slots=True)
class Persona:
    """Una persona del hogar."""

    _nombre: str

    def __post_init__(self) -> None:
        self._nombre = validar_texto_no_vacio(
            self._nombre, NombreInvalidoError, "El nombre de la persona"
        )

    @classmethod
    def crear(cls, *, nombre: str) -> Persona:
        """Crea una persona validando su nombre."""
        return cls(nombre)

    def get_nombre(self) -> str:
        return self._nombre
