"""Comida: clase padre de todo lo que puede guardarse en la heladera."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum

from app.domain.errores import (
    CantidadInvalidaError,
    NombreInvalidoError,
    TipoInvalidoError,
)


class TipoComida(StrEnum):
    """Categoría de la comida.

    Las clases hijas (Carne, Fruta, etc.) se agregarán cuando tengan datos o
    comportamientos propios. Mientras tanto, el tipo describe qué es.
    """

    FRUTA = "fruta"
    VERDURA = "verdura"
    CARNE = "carne"
    PESCADO = "pescado"
    PASTA = "pasta"
    LACTEO = "lacteo"
    OTRO = "otro"


@dataclass(frozen=True, slots=True)
class Comida:
    """Un alimento con nombre, vencimiento, cantidad y tipo.

    Es inmutable: sumar stock devuelve una nueva Comida en vez de modificar
    la original.
    """

    _nombre: str
    _fecha_vencimiento: date | None
    _cantidad: int
    _tipo: TipoComida

    def __post_init__(self) -> None:
        nombre = self._nombre.strip()
        if not nombre:
            raise NombreInvalidoError("El nombre de la comida no puede estar vacío")
        if self._cantidad <= 0:
            raise CantidadInvalidaError("La cantidad debe ser mayor a cero")
        try:
            tipo = TipoComida(self._tipo)
        except ValueError as exc:
            raise TipoInvalidoError(f"Tipo de comida desconocido: {self._tipo}") from exc

        object.__setattr__(self, "_nombre", nombre)
        object.__setattr__(self, "_tipo", tipo)

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None,
        cantidad: int,
        tipo: TipoComida | str = TipoComida.OTRO,
    ) -> Comida:
        """Crea una comida validando sus datos."""
        return cls(nombre, fecha_vencimiento, cantidad, tipo)

    def get_nombre(self) -> str:
        return self._nombre

    def get_fecha_vencimiento(self) -> date | None:
        return self._fecha_vencimiento

    def get_cantidad(self) -> int:
        return self._cantidad

    def get_tipo(self) -> TipoComida:
        return self._tipo

    def esta_vencida(self, fecha_actual: date | None = None) -> bool:
        """Indica si ya pasó la fecha de vencimiento (el día del vencimiento cuenta como válido)."""
        if self._fecha_vencimiento is None:
            return False
        hoy = fecha_actual if fecha_actual is not None else date.today()
        return self._fecha_vencimiento < hoy

    def combinar_con(self, otra: Comida) -> Comida:
        """Devuelve una comida nueva con las cantidades sumadas.

        Conserva la fecha de vencimiento más próxima para no perder de vista
        el lote que vence primero.
        """
        fecha = self._fecha_vencimiento
        otra_fecha = otra.get_fecha_vencimiento()
        if otra_fecha is not None and (fecha is None or otra_fecha < fecha):
            fecha = otra_fecha

        return replace(
            self,
            _cantidad=self._cantidad + otra.get_cantidad(),
            _fecha_vencimiento=fecha,
        )
