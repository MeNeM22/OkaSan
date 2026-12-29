"""Puertos del dominio: contratos que el exterior debe cumplir."""

from app.domain.puertos.repositorio_estado import (
    ConflictoDeVersionError,
    RepositorioEstado,
)

__all__ = ["ConflictoDeVersionError", "RepositorioEstado"]
