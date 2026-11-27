"""Fruta: comida de conservación media en heladera."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domain.comida import Comida, TipoComida


@dataclass(frozen=True, slots=True)
class Fruta(Comida):
    """Una fruta. El tipo FRUTA queda fijado por la clase."""

    _temporada: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        object.__setattr__(self, "_tipo", TipoComida.FRUTA)

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None,
        cantidad: int,
        temporada: str | None = None,
    ) -> Fruta:
        return cls(nombre, fecha_vencimiento, cantidad, TipoComida.FRUTA, temporada)

    def get_temporada(self) -> str | None:
        return self._temporada

    def get_dias_conservacion_recomendados(self) -> int:
        """Días orientativos en heladera."""
        return 7
