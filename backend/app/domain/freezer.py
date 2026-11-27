"""Freezer: contenedor de comida congelada."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.contenedor_comida import ContenedorComida


@dataclass(slots=True)
class Freezer(ContenedorComida):
    """Guarda comida a -18 °C o menos y estima su vencimiento en meses."""

    @property
    def medio(self) -> MedioConservacion:
        return MedioConservacion.CONGELADA
