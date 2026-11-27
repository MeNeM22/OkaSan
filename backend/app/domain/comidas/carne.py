"""Carne: comida que se conserva poco en heladera y varios meses en freezer."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.comidas.comida import Comida
from app.domain.comidas.tipo_comida import TipoComida


@dataclass(slots=True)
class Carne(Comida):
    """Un corte de carne. El nombre ya identifica el producto, sin campos extra."""

    TIPO = TipoComida.CARNE
