"""Tests de la clase Comida: sus getters y sus reglas."""

from datetime import date

import pytest

from app.domain.comida import Comida, TipoComida
from app.domain.errores import (
    CantidadInvalidaError,
    NombreInvalidoError,
    TipoInvalidoError,
)


def test_crear_comida_expone_sus_datos_con_getters():
    vencimiento = date(2026, 12, 10)

    comida = Comida.crear(
        nombre="  Manzanas  ",
        fecha_vencimiento=vencimiento,
        cantidad=3,
        tipo="fruta",
    )

    assert comida.get_nombre() == "Manzanas"
    assert comida.get_fecha_vencimiento() == vencimiento
    assert comida.get_cantidad() == 3
    assert comida.get_tipo() is TipoComida.FRUTA


def test_crear_comida_por_defecto_es_tipo_otro():
    comida = Comida.crear(nombre="Arroz", fecha_vencimiento=None, cantidad=1)

    assert comida.get_tipo() is TipoComida.OTRO


@pytest.mark.parametrize(
    ("nombre", "cantidad", "tipo", "error"),
    [
        ("   ", 1, "fruta", NombreInvalidoError),
        ("Manzanas", 0, "fruta", CantidadInvalidaError),
        ("Manzanas", 1, "insecto", TipoInvalidoError),
    ],
)
def test_crear_valida_los_datos(nombre, cantidad, tipo, error):
    with pytest.raises(error):
        Comida.crear(
            nombre=nombre,
            fecha_vencimiento=None,
            cantidad=cantidad,
            tipo=tipo,
        )


def test_esta_vencida():
    comida = Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
        tipo="fruta",
    )

    assert comida.esta_vencida(date(2026, 12, 9)) is False
    assert comida.esta_vencida(date(2026, 12, 10)) is False
    assert comida.esta_vencida(date(2026, 12, 11)) is True

    sin_vencimiento = Comida.crear(nombre="Arroz", fecha_vencimiento=None, cantidad=1)
    assert sin_vencimiento.esta_vencida(date(2030, 1, 1)) is False


def test_aumentar_cantidad_modifica_la_misma_comida():
    comida = Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
        tipo="fruta",
    )

    comida.aumentar_cantidad(1)

    assert comida.get_cantidad() == 4

    with pytest.raises(CantidadInvalidaError):
        comida.aumentar_cantidad(0)


def test_combinar_con_suma_cantidades_y_conserva_la_fecha_mas_proxima():
    primera = Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
        tipo="fruta",
    )
    segunda = Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 15),
        cantidad=1,
        tipo="fruta",
    )

    primera.combinar_con(segunda)

    assert primera.get_cantidad() == 4
    assert primera.get_fecha_vencimiento() == date(2026, 12, 10)


def test_combinar_con_toma_la_fecha_mas_proxima_incluso_si_viene_despues():
    antigua = Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
        tipo="fruta",
    )
    nueva = Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 15),
        cantidad=1,
        tipo="fruta",
    )

    nueva.combinar_con(antigua)

    assert nueva.get_fecha_vencimiento() == date(2026, 12, 10)
