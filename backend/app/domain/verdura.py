"""Verdura: comida de conservación media en heladera."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domain.comida import Comida, TipoComida


@dataclass(frozen=True, slots=True)
class Verdura(Comida):
    """Una verdura. El tipo VERDURA queda fijado por la clase."""

    _temporada: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        object.__setattr__(self, "_tipo", TipoComida.VERDURA)

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None,
        cantidad: int,
        temporada: str | None = None,
    ) -> Verdura:
        return cls(nombre, fecha_vencimiento, cantidad, TipoComida.VERDURA, temporada)

    def get_temporada(self) -> str | None:
        return self._temporada

    def get_dias_conservacion_recomendados(self) -> int:
        """Días orientativos en heladera."""
        return 5
