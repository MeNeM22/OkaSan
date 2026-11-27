"""Heladera: contenedor de comida refrigerada."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.contenedor_comida import ContenedorComida


@dataclass(slots=True)
class Heladera(ContenedorComida):
    """Guarda comida a 4 °C o menos y estima su vencimiento en días."""

    @property
    def medio(self) -> MedioConservacion:
        return MedioConservacion.REFRIGERADA
