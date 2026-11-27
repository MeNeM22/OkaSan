"""Pescado: comida con conservación corta en heladera y media en freezer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.domain.comidas.comida import Comida
from app.domain.comidas.tipo_comida import TipoComida


@dataclass(slots=True)
class Pescado(Comida):
    """Un pescado. El tipo PESCADO queda fijado por la clase."""

    TIPO = TipoComida.PESCADO

    _origen: str | None = None

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None = None,
        cantidad: int,
        origen: str | None = None,
    ) -> Pescado:
        """Crea un pescado, con origen opcional."""
        return cls(nombre, fecha_vencimiento, cantidad, _origen=origen)

    def get_origen(self) -> str | None:
        return self._origen
