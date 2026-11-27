"""Fruta: conservación variable en heladera y larga en freezer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domain.comidas.comida import Comida
from app.domain.comidas.tipo_comida import TipoComida


@dataclass(slots=True)
class Fruta(Comida):
    """Una fruta. El tipo FRUTA queda fijado por la clase."""

    TIPO = TipoComida.FRUTA

    _temporada: str | None = None

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None = None,
        cantidad: int,
        temporada: str | None = None,
    ) -> Fruta:
        """Crea una fruta, con temporada opcional."""
        return cls(nombre, fecha_vencimiento, cantidad, _temporada=temporada)

    def get_temporada(self) -> str | None:
        return self._temporada
