"""Categorías de comida que puede guardarse en heladera o freezer."""

from enum import StrEnum


class TipoComida(StrEnum):
    """Categoría de la comida.

    Las clases hijas de `Comida` fijan su tipo automáticamente.
    """

    FRUTA = "fruta"
    VERDURA = "verdura"
    CARNE = "carne"
    PESCADO = "pescado"
    PASTA = "pasta"
    LACTEO = "lacteo"
    OTRO = "otro"
