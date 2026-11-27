"""Comida: clase padre de todo lo que puede guardarse en la heladera."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.domain.errores import (
    CantidadInvalidaError,
    NombreInvalidoError,
    TipoInvalidoError,
)


class TipoComida(StrEnum):
    """Categoría de la comida.

    Las clases hijas (Carne, Fruta, etc.) fijan su tipo automáticamente.
    """

    FRUTA = "fruta"
    VERDURA = "verdura"
    CARNE = "carne"
    PESCADO = "pescado"
    PASTA = "pasta"
    LACTEO = "lacteo"
    OTRO = "otro"


@dataclass(slots=True)
class Comida:
    """Un alimento con nombre, vencimiento, cantidad y tipo.

    Es mutable: `aumentar_cantidad()` suma unidades sobre esta misma comida.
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

        self._nombre = nombre
        self._tipo = tipo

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

    def aumentar_cantidad(self, cantidad: int) -> None:
        """Suma unidades a esta misma comida."""
        if cantidad <= 0:
            raise CantidadInvalidaError("La cantidad a agregar debe ser mayor a cero")
        self._cantidad += cantidad

    def esta_vencida(self, fecha_actual: date | None = None) -> bool:
        """Indica si ya pasó la fecha de vencimiento (el día del vencimiento cuenta como válido)."""
        if self._fecha_vencimiento is None:
            return False
        hoy = fecha_actual if fecha_actual is not None else date.today()
        return self._fecha_vencimiento < hoy

    def combinar_con(self, otra: Comida) -> None:
        """Suma otra comida a esta y conserva la fecha de vencimiento más próxima."""
        self.aumentar_cantidad(otra.get_cantidad())
        otra_fecha = otra.get_fecha_vencimiento()
        if otra_fecha is not None and (
            self._fecha_vencimiento is None or otra_fecha < self._fecha_vencimiento
        ):
            self._fecha_vencimiento = otra_fecha
