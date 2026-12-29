"""Contratos entre el dominio y el mundo exterior.

El dominio y la aplicación solo conocen estos contratos. El medio real (JSON
hoy, Postgres mañana) se decide en los adaptadores y se conecta aquí.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from app.domain.estado import Estado

MENSAJE_CONFLICTO = (
    "Otra persona cambió el hogar. Recargá la página y probá de nuevo."
)


class ConflictoDeVersionError(Exception):
    """Otro guardado cambió el hogar antes: no se escribió nada."""

    def __init__(self, mensaje: str = MENSAJE_CONFLICTO) -> None:
        super().__init__(mensaje)


@runtime_checkable
class RepositorioEstado(Protocol):
    """Guarda y carga el estado de un hogar identificado por su hash.

    Cada estado guardado tiene una versión. Quien guarda dice cuál leyó; si
    otro guardó antes, el guardado se rechaza con un error de conflicto y no
    se escribe nada.
    """

    def cargar(self, hogar_id: str) -> tuple[Estado, int] | None:
        """Devuelve el estado de ese hogar y su versión, o None si no tiene uno."""

    def guardar(self, estado: Estado, hogar_id: str, version_esperada: int) -> int:
        """Guarda si la versión guardada es la esperada y devuelve la nueva.

        Si la versión no coincide, lanza un error de conflicto sin escribir.
        """
