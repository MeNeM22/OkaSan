"""Errores de los adaptadores de salida, separados de los del dominio."""

MENSAJE_CONFLICTO = (
    "Otra persona cambió el hogar. Recargá la página y probá de nuevo."
)


class ErrorDeDatosGuardados(Exception):
    """Los datos guardados no se pueden leer o no tienen el formato esperado."""


class ConflictoDeVersionError(Exception):
    """Otro guardado cambió el hogar antes: no se escribió nada."""

    def __init__(self, mensaje: str = MENSAJE_CONFLICTO) -> None:
        super().__init__(mensaje)
