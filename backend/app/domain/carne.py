"""Carne: comida que se conserva poco tiempo en heladera si no se congela."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domain.comida import Comida, TipoComida


@dataclass(frozen=True, slots=True)
class Carne(Comida):
    """Un corte de carne. El tipo CARNE queda fijado por la clase."""

    _corte: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        object.__setattr__(self, "_tipo", TipoComida.CARNE)

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None,
        cantidad: int,
        corte: str | None = None,
    ) -> Carne:
        return cls(nombre, fecha_vencimiento, cantidad, TipoComida.CARNE, corte)

    def get_corte(self) -> str | None:
        return self._corte

    def get_dias_conservacion_recomendados(self) -> int:
        """Días orientativos en heladera, sin congelar. Se ajustará al sumar Freezer."""
        return 3
