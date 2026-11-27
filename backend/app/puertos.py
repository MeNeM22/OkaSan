"""Contratos entre el dominio y el mundo exterior.

El dominio y la aplicación solo conocen estos contratos. El medio real (JSON
hoy, SQLite mañana) se decide en la infraestructura y se conecta aquí.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.estado import Estado


@runtime_checkable
class RepositorioEstado(Protocol):
    """Guarda y carga el estado completo del hogar."""

    def cargar(self) -> Estado | None:
        """Devuelve el estado guardado, o None si todavía no hay ninguno."""

    def guardar(self, estado: Estado) -> None:
        """Guarda el estado, reemplazando al anterior."""
