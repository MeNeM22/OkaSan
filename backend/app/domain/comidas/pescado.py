"""Pescado: comida con conservación corta en heladera y media en freezer."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.comidas.comida_con_dato_extra import ComidaConDatoExtra
from app.domain.comidas.tipo_comida import TipoComida


@dataclass(slots=True)
class Pescado(ComidaConDatoExtra):
    """Un pescado. El tipo PESCADO queda fijado por la clase."""

    TIPO = TipoComida.PESCADO
    NOMBRE_CAMPO = "origen"
    MENSAJE_EXTRA = "El origen debe ser texto o None"

    def get_origen(self) -> str | None:
        return self._extra
