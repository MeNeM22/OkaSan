"""Verdura: conservación media en heladera y larga en freezer."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.comidas.comida_con_dato_extra import ComidaConDatoExtra
from app.domain.comidas.tipo_comida import TipoComida


@dataclass(slots=True)
class Verdura(ComidaConDatoExtra):
    """Una verdura. El tipo VERDURA queda fijado por la clase."""

    TIPO = TipoComida.VERDURA
    NOMBRE_CAMPO = "temporada"
    MENSAJE_EXTRA = "La temporada debe ser texto o None"

    def get_temporada(self) -> str | None:
        return self._extra
