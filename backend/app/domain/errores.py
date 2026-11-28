"""Errores del dominio del hogar.

El núcleo define sus propias excepciones. Todavía no hay nadie afuera que las
traduzca: eso se verá cuando se agregue una interfaz.
"""


class DominioError(Exception):
    """Base para todos los errores del dominio."""


class NombreInvalidoError(DominioError):
    """El nombre de una comida, persona o tarea no es válido."""


class CantidadInvalidaError(DominioError):
    """La cantidad de comida no es válida."""


class FechaVencimientoInvalidaError(DominioError):
    """La fecha de vencimiento de una comida no es una fecha."""


class FechaEstimadaInvalidaError(DominioError):
    """El indicador de fecha estimada debe ser verdadero o falso."""


class DatoOpcionalInvalidoError(DominioError):
    """Un dato opcional de la comida debe ser texto o None."""


class ObjetoInvalidoError(DominioError):
    """Se pasó un objeto del tipo equivocado al dominio."""


class ComidasDistintasError(DominioError):
    """Se intentó combinar comidas de nombre o tipo distinto."""


class ComidaEnUsoError(DominioError):
    """La comida ya está guardada en un contenedor."""


class ComidaNoEncontradaError(DominioError):
    """No hay comida con ese nombre en el contenedor."""


class EstadoInvalidoError(DominioError):
    """El estado de una tarea no es reconocido."""


class FechaLimiteInvalidaError(DominioError):
    """La fecha límite de una tarea no es una fecha."""


class ResponsableInvalidoError(DominioError):
    """El responsable de una tarea debe ser una Persona."""


class TareaNoEncontradaError(DominioError):
    """No existe una tarea con ese nombre."""


class TareaYaExisteError(DominioError):
    """Ya existe una tarea con ese nombre."""
