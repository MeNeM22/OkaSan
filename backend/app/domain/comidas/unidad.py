"""Unidad con la que se mide una comida: unidades sueltas o gramos."""

from __future__ import annotations

from enum import StrEnum


class Unidad(StrEnum):
    """Cómo se cuenta una comida. Sin elegir nada se cuentan unidades."""

    UNIDADES = "unidades"
    GRAMOS = "gramos"

    def texto(self, cantidad: int) -> str:
        """Texto corto para mostrar: "3" o "500 g"."""
        return f"{cantidad} g" if self is Unidad.GRAMOS else str(cantidad)
