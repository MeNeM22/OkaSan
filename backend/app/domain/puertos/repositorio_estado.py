"""Contratos entre el dominio y el mundo exterior.

El dominio y la aplicación solo conocen estos contratos. El medio real (JSON
hoy, Postgres mañana) se decide en los adaptadores y se conecta aquí.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.domain.estado import Estado


@runtime_checkable
class RepositorioEstado(Protocol):
    """Guarda y carga el estado de un hogar identificado por su hash."""

    def cargar(self, hogar_id: str) -> Estado | None:
        """Devuelve el estado de ese hogar, o None si todavía no tiene uno."""

    def guardar(self, estado: Estado, hogar_id: str) -> None:
        """Guarda el estado de ese hogar, reemplazando al anterior."""
