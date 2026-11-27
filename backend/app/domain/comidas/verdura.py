"""Verdura: conservación media en heladera y larga en freezer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Self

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
    ) -> Self:
        """Crea una verdura, con temporada opcional."""
        return cls(nombre, fecha_vencimiento, cantidad, _temporada=temporada)

    @classmethod
    def restaurar(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None,
        cantidad: int,
        fecha_es_estimada: bool = False,
        temporada: str | None = None,
    ) -> Self:
        """Reconstruye una verdura guardada, conservando su temporada y su fecha."""
        comida = super().restaurar(
            nombre=nombre,
            fecha_vencimiento=fecha_vencimiento,
            cantidad=cantidad,
            fecha_es_estimada=fecha_es_estimada,
        )
        comida._temporada = temporada
        return comida

    def get_temporada(self) -> str | None:
        return self._temporada
