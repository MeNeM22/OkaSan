"""Lácteo: comida que se guarda en heladera o freezer."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.comidas.comida import Comida
from app.domain.comidas.tipo_comida import TipoComida


@dataclass(slots=True)
class Lacteo(Comida):
    """Un lácteo. El nombre ya identifica el producto, sin campos extra."""

    TIPO = TipoComida.LACTEO
