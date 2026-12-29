"""Errores de los adaptadores de salida, separados de los del dominio.

El error de conflicto de versión pertenece al puerto `RepositorioEstado`; se
reexporta acá para no romper a quien ya lo importaba de este módulo.
"""

from app.domain.puertos.repositorio_estado import (
    MENSAJE_CONFLICTO,
    ConflictoDeVersionError,
)

__all__ = ["MENSAJE_CONFLICTO", "ConflictoDeVersionError", "ErrorDeDatosGuardados"]


class ErrorDeDatosGuardados(Exception):
    """Los datos guardados no se pueden leer o no tienen el formato esperado."""
