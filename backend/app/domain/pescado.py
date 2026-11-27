"""Pescado: comida con conservación aún más corta que la carne en heladera."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domain.comida import Comida, TipoComida


@dataclass(frozen=True, slots=True)
class Pescado(Comida):
    """Un pescado. El tipo PESCADO queda fijado por la clase."""

    _origen: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        object.__setattr__(self, "_tipo", TipoComida.PESCADO)

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None,
        cantidad: int,
        origen: str | None = None,
    ) -> Pescado:
        return cls(nombre, fecha_vencimiento, cantidad, TipoComida.PESCADO, origen)

    def get_origen(self) -> str | None:
        return self._origen

    def get_dias_conservacion_recomendados(self) -> int:
        """Días orientativos en heladera, sin congelar."""
        return 2
