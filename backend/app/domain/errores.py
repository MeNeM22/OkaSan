"""Errores del dominio de la heladera.

El núcleo define sus propias excepciones. Todavía no hay nadie afuera que las
traduzca: eso se verá cuando se agregue una interfaz.
"""


class DominioError(Exception):
    """Base para todos los errores del dominio."""


class NombreInvalidoError(DominioError):
    """El nombre de la comida no es válido."""


class CantidadInvalidaError(DominioError):
    """La cantidad de comida no es válida."""


class TipoInvalidoError(DominioError):
    """El tipo de comida no es reconocido."""


class ComidaNoEncontradaError(DominioError):
    """No hay comida con ese nombre en la heladera."""
