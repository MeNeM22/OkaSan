"""Carne: comida que se conserva poco en heladera si no se congela."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.heladera.comida import Comida
from app.domain.heladera.tipo_comida import TipoComida


@dataclass(slots=True)
class Carne(Comida):
    """Un corte de carne. El nombre ya identifica el producto, sin campos extra."""

    TIPO = TipoComida.CARNE
