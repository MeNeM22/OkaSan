"""Comida: clase padre de todo lo que puede guardarse en la heladera."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import ClassVar

from app.domain.errores import (
    CantidadInvalidaError,
    ComidasDistintasError,
    NombreInvalidoError,
)
from app.domain.heladera.conservacion import dias_conservacion_recomendados
from app.domain.heladera.tipo_comida import TipoComida
from app.domain.nombres import normalizar_nombre


def _validar_cantidad(cantidad: int, mensaje: str) -> None:
    if isinstance(cantidad, bool) or not isinstance(cantidad, int) or cantidad <= 0:
        raise CantidadInvalidaError(mensaje)


@dataclass(slots=True)
class Comida:
    """Un alimento con nombre, vencimiento, cantidad y tipo.

    Si no se informa `fecha_vencimiento`, se estima según el tipo.
    `get_fecha_es_estimada()` permite saber si se estimó o la puso el usuario.
    """

    TIPO: ClassVar[TipoComida] = TipoComida.OTRO

    _nombre: str
    _fecha_vencimiento: date | None
    _cantidad: int
    _tipo: TipoComida = TipoComida.OTRO
    _fecha_es_estimada: bool = False

    def __post_init__(self) -> None:
        nombre = self._nombre.strip()
        if not nombre:
            raise NombreInvalidoError("El nombre de la comida no puede estar vacío")
        _validar_cantidad(self._cantidad, "La cantidad debe ser mayor a cero")

        self._nombre = nombre
        self._tipo = TipoComida(type(self).TIPO)
        if self._fecha_vencimiento is None:
            dias = dias_conservacion_recomendados(self._tipo)
            if dias is not None:
                self._fecha_vencimiento = date.today() + timedelta(days=dias)
                self._fecha_es_estimada = True

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None = None,
        cantidad: int,
    ) -> Comida:
        """Crea una comida, estimando el vencimiento si no se informa."""
        return cls(nombre, fecha_vencimiento, cantidad)

    def get_nombre(self) -> str:
        return self._nombre

    def get_fecha_vencimiento(self) -> date | None:
        return self._fecha_vencimiento

    def get_cantidad(self) -> int:
        return self._cantidad

    def get_tipo(self) -> TipoComida:
        return self._tipo

    def get_fecha_es_estimada(self) -> bool:
        return self._fecha_es_estimada

    def get_dias_conservacion_recomendados(self) -> int | None:
        """Días estimados en heladera, o None si el tipo no tiene estimación."""
        return dias_conservacion_recomendados(self._tipo)

    def aumentar_cantidad(self, cantidad: int) -> None:
        """Suma unidades a esta misma comida."""
        _validar_cantidad(cantidad, "La cantidad a agregar debe ser mayor a cero")
        self._cantidad += cantidad

    def esta_vencida(self, fecha_actual: date | None = None) -> bool:
        """Indica si ya pasó la fecha de vencimiento (el día del vencimiento cuenta como válido)."""
        if self._fecha_vencimiento is None:
            return False
        hoy = fecha_actual if fecha_actual is not None else date.today()
        return self._fecha_vencimiento < hoy

    def combinar_con(self, otra: Comida) -> None:
        """Suma otra comida igual y conserva la fecha de vencimiento más próxima."""
        mismo_nombre = normalizar_nombre(self.get_nombre()) == normalizar_nombre(otra.get_nombre())
        if not mismo_nombre or self.get_tipo() is not otra.get_tipo():
            raise ComidasDistintasError("Solo se puede combinar comida del mismo nombre y tipo")

        self.aumentar_cantidad(otra.get_cantidad())
        otra_fecha = otra.get_fecha_vencimiento()
        if otra_fecha is not None and (
            self._fecha_vencimiento is None or otra_fecha < self._fecha_vencimiento
        ):
            self._fecha_vencimiento = otra_fecha
            self._fecha_es_estimada = otra.get_fecha_es_estimada()
