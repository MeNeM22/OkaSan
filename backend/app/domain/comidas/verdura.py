"""Verdura: conservación media en heladera y larga en freezer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domain.comidas.comida import Comida
from app.domain.comidas.tipo_comida import TipoComida


@dataclass(slots=True)
class Verdura(Comida):
    """Una verdura. El tipo VERDURA queda fijado por la clase."""

    TIPO = TipoComida.VERDURA

    _temporada: str | None = None

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None = None,
        cantidad: int,
        temporada: str | None = None,
    ) -> Verdura:
        """Crea una verdura, con temporada opcional."""
        return cls(nombre, fecha_vencimiento, cantidad, _temporada=temporada)

    def get_temporada(self) -> str | None:
        return self._temporada
