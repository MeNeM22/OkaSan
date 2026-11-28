"""Pescado: comida con conservación corta en heladera y media en freezer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Self

from app.domain.comidas.comida import Comida, validar_texto_opcional
from app.domain.comidas.tipo_comida import TipoComida


@dataclass(slots=True)
class Pescado(Comida):
    """Un pescado. El tipo PESCADO queda fijado por la clase."""

    TIPO = TipoComida.PESCADO

    _origen: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        validar_texto_opcional(self._origen, "El origen debe ser texto o None")

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None = None,
        cantidad: int,
        origen: str | None = None,
    ) -> Self:
        """Crea un pescado, con origen opcional."""
        return cls(nombre, fecha_vencimiento, cantidad, _origen=origen)

    @classmethod
    def restaurar(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None,
        cantidad: int,
        fecha_es_estimada: bool = False,
        origen: str | None = None,
    ) -> Self:
        """Reconstruye un pescado guardado, conservando su origen y su fecha."""
        validar_texto_opcional(origen, "El origen debe ser texto o None")
        comida = super().restaurar(
            nombre=nombre,
            fecha_vencimiento=fecha_vencimiento,
            cantidad=cantidad,
            fecha_es_estimada=fecha_es_estimada,
        )
        comida._origen = origen
        return comida

    def get_origen(self) -> str | None:
        return self._origen
