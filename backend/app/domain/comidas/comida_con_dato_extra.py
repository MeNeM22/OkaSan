"""Base para comidas con un dato textual opcional (temporada, origen, ...)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Self

from app.domain.comidas.comida import Comida, validar_texto_opcional
from app.domain.comidas.unidad import Unidad


@dataclass(slots=True)
class ComidaConDatoExtra(Comida):
    """Comida con un campo extra opcional.

    Las subclases solo definen `TIPO`, `NOMBRE_CAMPO` y `MENSAJE_EXTRA`. La
    validación y la creación/restauración viven acá para que un dato que viene
    de un formulario y uno que viene de Supabase se traten igual.

    `@dataclass(slots=True)` recrea la clase, así que `super()` sin argumentos
    apuntaría a la clase anterior y fallaría: las llamadas van con la base
    explícita.
    """

    NOMBRE_CAMPO = "extra"
    MENSAJE_EXTRA = "El dato extra debe ser texto o None"

    _extra: str | None = None

    def __post_init__(self) -> None:
        Comida.__post_init__(self)
        validar_texto_opcional(self._extra, self.MENSAJE_EXTRA)

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None = None,
        cantidad: int,
        unidad: Unidad = Unidad.UNIDADES,
        **campo_extra: object,
    ) -> Self:
        return super(ComidaConDatoExtra, cls).crear(
            nombre=nombre,
            fecha_vencimiento=fecha_vencimiento,
            cantidad=cantidad,
            unidad=unidad,
            **cls._campos_constructor(campo_extra),
        )

    @classmethod
    def restaurar(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None,
        cantidad: int,
        unidad: Unidad = Unidad.UNIDADES,
        fecha_es_estimada: bool = False,
        **campo_extra: object,
    ) -> Self:
        return super(ComidaConDatoExtra, cls).restaurar(
            nombre=nombre,
            fecha_vencimiento=fecha_vencimiento,
            cantidad=cantidad,
            unidad=unidad,
            fecha_es_estimada=fecha_es_estimada,
            **cls._campos_constructor(campo_extra),
        )

    @classmethod
    def _campos_constructor(cls, campo_extra: dict[str, object]) -> dict[str, object]:
        """Traduce el nombre público del campo al campo interno `_extra`."""
        valor = campo_extra.pop(cls.NOMBRE_CAMPO, None)
        return {"_extra": valor, **campo_extra}
