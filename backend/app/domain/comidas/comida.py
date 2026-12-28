"""Comida: clase padre de todo lo que puede guardarse en heladera o freezer."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, ClassVar, Self

from app.domain.comidas.conservacion import (
    MedioConservacion,
    estimar_vencimiento,
    plazo_recomendado,
)
from app.domain.comidas.tipo_comida import TipoComida
from app.domain.comidas.unidad import Unidad
from app.domain.errores import (
    CantidadInvalidaError,
    ComidaEnUsoError,
    ComidasDistintasError,
    DatoOpcionalInvalidoError,
    FechaEstimadaInvalidaError,
    FechaVencimientoInvalidaError,
    NombreInvalidoError,
)
from app.domain.nombres import mismo_nombre, validar_texto_no_vacio
from app.domain.vencimientos import dias_restantes

if TYPE_CHECKING:
    from app.domain.contenedor_comida import ContenedorComida


def _validar_cantidad(cantidad: int, mensaje: str) -> None:
    if isinstance(cantidad, bool) or not isinstance(cantidad, int) or cantidad <= 0:
        raise CantidadInvalidaError(mensaje)


def se_pueden_combinar(una: Comida, otra: Comida) -> bool:
    """Única regla de «se pueden combinar»: nombre, tipo y unidad.

    La usan la validación previa al mover y `combinar_con`, así no se separan.
    """
    return (
        mismo_nombre(una.get_nombre(), otra.get_nombre())
        and una.get_tipo() is otra.get_tipo()
        and una.get_unidad() is otra.get_unidad()
    )


def validar_texto_opcional(valor: object, mensaje: str) -> None:
    """Acepta solo texto o None para los datos extra de una comida."""
    if valor is not None and not isinstance(valor, str):
        raise DatoOpcionalInvalidoError(mensaje)


@dataclass(slots=True)
class Comida:
    """Un alimento con nombre, vencimiento, cantidad y tipo.

    Si no se informa `fecha_vencimiento`, se estima para heladera según el tipo.
    Al guardarla en otro medio, el contenedor recalcula la estimación.
    `get_fecha_es_estimada()` permite saber si la fecha la puso el usuario.
    """

    TIPO: ClassVar[TipoComida] = TipoComida.OTRO

    _nombre: str
    _fecha_vencimiento: date | None
    _cantidad: int
    _unidad: Unidad = Unidad.UNIDADES
    _tipo: TipoComida = field(init=False, default=TipoComida.OTRO)
    _fecha_es_estimada: bool = field(init=False, default=False)
    _contenedor: ContenedorComida | None = field(
        default=None, init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        self._nombre = validar_texto_no_vacio(
            self._nombre, NombreInvalidoError, "El nombre de la comida"
        )
        _validar_cantidad(self._cantidad, "La cantidad debe ser mayor a cero")
        self._unidad = Unidad(self._unidad)
        if self._fecha_vencimiento is not None and not isinstance(self._fecha_vencimiento, date):
            raise FechaVencimientoInvalidaError("La fecha de vencimiento debe ser una fecha")

        self._tipo = TipoComida(type(self).TIPO)
        if self._fecha_vencimiento is None:
            self._estimar_vencimiento(MedioConservacion.REFRIGERADA)

    @classmethod
    def crear(
        cls,
        *,
        nombre: str,
        fecha_vencimiento: date | None = None,
        cantidad: int,
        unidad: Unidad = Unidad.UNIDADES,
        **campos_constructor: object,
    ) -> Self:
        """Crea una comida, estimando el vencimiento si no se informa."""
        return cls(
            nombre, fecha_vencimiento, cantidad, _unidad=unidad, **campos_constructor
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
        **campos_constructor: object,
    ) -> Self:
        """Reconstruye una comida ya guardada, sin volver a estimar su fecha."""
        if not isinstance(fecha_es_estimada, bool):
            raise FechaEstimadaInvalidaError("La fecha estimada debe ser verdadero o falso")
        comida = cls(
            nombre, fecha_vencimiento, cantidad, _unidad=unidad, **campos_constructor
        )
        comida._fecha_es_estimada = fecha_es_estimada
        return comida

    def get_nombre(self) -> str:
        return self._nombre

    def get_fecha_vencimiento(self) -> date | None:
        return self._fecha_vencimiento

    def get_cantidad(self) -> int:
        return self._cantidad

    def get_unidad(self) -> Unidad:
        return self._unidad

    def get_tipo(self) -> TipoComida:
        return self._tipo

    def get_fecha_es_estimada(self) -> bool:
        return self._fecha_es_estimada

    def get_plazo_conservacion(self, medio: MedioConservacion) -> int | None:
        """Días o meses estimados en el medio indicado, o None si no hay estimación."""
        return plazo_recomendado(self._tipo, medio)

    def get_dias_conservacion_recomendados(self) -> int | None:
        """Días estimados en heladera, o None si el tipo no tiene estimación."""
        return self.get_plazo_conservacion(MedioConservacion.REFRIGERADA)

    def get_meses_conservacion_recomendados(self) -> int | None:
        """Meses estimados en freezer, o None si el tipo no tiene estimación."""
        return self.get_plazo_conservacion(MedioConservacion.CONGELADA)

    def actualizar_vencimiento_estimado(self, medio: MedioConservacion) -> None:
        """Recalcula la fecha estimada al cambiar de medio.

        No toca las fechas puestas por el usuario: solo recalcula cuando la
        fecha estaba estimada por el sistema.
        """
        if not self._fecha_es_estimada:
            return
        self._estimar_vencimiento(medio)

    def _estimar_vencimiento(self, medio: MedioConservacion) -> None:
        estimada = estimar_vencimiento(self._tipo, medio)
        if estimada is not None:
            self._fecha_vencimiento = estimada
            self._fecha_es_estimada = True

    def aumentar_cantidad(self, cantidad: int) -> None:
        """Suma unidades a esta misma comida."""
        _validar_cantidad(cantidad, "La cantidad a agregar debe ser mayor a cero")
        self._cantidad += cantidad

    def dias_para_vencer(self, fecha_actual: date | None = None) -> int | None:
        """Días que faltan; negativo si ya venció, None si no tiene fecha."""
        return dias_restantes(self._fecha_vencimiento, fecha_actual)

    def esta_vencida(self, fecha_actual: date | None = None) -> bool:
        """Indica si ya pasó la fecha de vencimiento (el día del vencimiento cuenta como válido)."""
        dias = self.dias_para_vencer(fecha_actual)
        return dias is not None and dias < 0

    def combinar_con(self, otra: Comida) -> None:
        """Suma otra comida igual y conserva la fecha de vencimiento más próxima."""
        if not se_pueden_combinar(self, otra):
            raise ComidasDistintasError(
                "Solo se puede combinar comida del mismo nombre y tipo, con la misma unidad"
            )

        self.aumentar_cantidad(otra.get_cantidad())
        otra_fecha = otra.get_fecha_vencimiento()
        if otra_fecha is not None and (
            self._fecha_vencimiento is None or otra_fecha < self._fecha_vencimiento
        ):
            self._fecha_vencimiento = otra_fecha
            self._fecha_es_estimada = otra.get_fecha_es_estimada()

    def _asignar_contenedor(self, contenedor: ContenedorComida) -> None:
        """Registra el contenedor que guarda esta comida."""
        if self._contenedor is not None:
            raise ComidaEnUsoError("Esta comida ya está guardada en un contenedor")
        self._contenedor = contenedor

    def _liberar_contenedor(self, contenedor: ContenedorComida) -> None:
        """Quita el registro del contenedor al sacar la comida."""
        if self._contenedor is contenedor:
            self._contenedor = None
