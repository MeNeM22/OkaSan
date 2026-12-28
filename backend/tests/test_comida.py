"""Tests de la clase Comida: getters, estimación de vencimiento y reglas."""

from datetime import date, timedelta

import pytest

from app.domain.comidas.carne import Carne
from app.domain.comidas.comida import Comida
from app.domain.comidas.conservacion import (
    MedioConservacion,
    estimar_vencimiento,
)
from app.domain.comidas.fruta import Fruta
from app.domain.comidas.tipo_comida import TipoComida
from app.domain.errores import (
    CantidadInvalidaError,
    ComidasDistintasError,
    FechaEstimadaInvalidaError,
    FechaVencimientoInvalidaError,
    NombreInvalidoError,
)
from app.domain.fechas import hoy


def test_crear_comida_expone_sus_datos_con_getters():
    vencimiento = date(2026, 12, 10)

    comida = Comida.crear(nombre="  Manzanas  ", fecha_vencimiento=vencimiento, cantidad=3)

    assert comida.get_nombre() == "Manzanas"
    assert comida.get_fecha_vencimiento() == vencimiento
    assert comida.get_cantidad() == 3
    assert comida.get_tipo() is TipoComida.OTRO
    assert comida.get_fecha_es_estimada() is False


def test_no_se_puede_crear_comida_invalida():
    with pytest.raises(NombreInvalidoError):
        Comida.crear(nombre=123, cantidad=1)

    with pytest.raises(NombreInvalidoError):
        Comida(123, None, 1)

    with pytest.raises(NombreInvalidoError):
        Comida("", None, 1)

    with pytest.raises(NombreInvalidoError):
        Comida.restaurar(nombre=123, fecha_vencimiento=None, cantidad=1)

    with pytest.raises(FechaVencimientoInvalidaError):
        Comida.crear(nombre="Manzanas", fecha_vencimiento="2026-12-10", cantidad=1)

    with pytest.raises(FechaVencimientoInvalidaError):
        Comida("Manzanas", "2026-12-10", 1)


def test_no_se_puede_restaurar_comida_con_fecha_estimada_invalida():
    with pytest.raises(FechaEstimadaInvalidaError):
        Comida.restaurar(
            nombre="Manzanas",
            fecha_vencimiento=None,
            cantidad=1,
            fecha_es_estimada="sí",
        )


def test_el_vencimiento_se_estima_segun_el_tipo_cuando_no_se_pasa():
    fruta = Fruta.crear(nombre="Manzanas", cantidad=3)

    assert fruta.get_fecha_vencimiento() == hoy() + timedelta(days=7)
    assert fruta.get_fecha_es_estimada() is True
    assert fruta.get_dias_conservacion_recomendados() == 7

    generica = Comida.crear(nombre="Arroz", cantidad=1)
    assert generica.get_fecha_vencimiento() is None
    assert generica.get_fecha_es_estimada() is False
    assert generica.get_dias_conservacion_recomendados() is None


def test_una_fecha_explicita_no_se_marca_como_estimada():
    vencimiento = date(2026, 12, 10)

    comida = Fruta.crear(nombre="Manzanas", fecha_vencimiento=vencimiento, cantidad=3)

    assert comida.get_fecha_vencimiento() == vencimiento
    assert comida.get_fecha_es_estimada() is False


@pytest.mark.parametrize(
    ("nombre", "cantidad", "error"),
    [
        ("   ", 1, NombreInvalidoError),
        ("Manzanas", 0, CantidadInvalidaError),
        ("Manzanas", -1, CantidadInvalidaError),
        ("Manzanas", "3", CantidadInvalidaError),
        ("Manzanas", True, CantidadInvalidaError),
    ],
)
def test_crear_valida_los_datos(nombre, cantidad, error):
    with pytest.raises(error):
        Comida.crear(nombre=nombre, cantidad=cantidad)


def test_aumentar_cantidad_modifica_la_misma_comida():
    comida = Comida.crear(nombre="Manzanas", cantidad=3)

    comida.aumentar_cantidad(1)

    assert comida.get_cantidad() == 4

    with pytest.raises(CantidadInvalidaError):
        comida.aumentar_cantidad(0)

    with pytest.raises(CantidadInvalidaError):
        comida.aumentar_cantidad(-1)

    with pytest.raises(CantidadInvalidaError):
        comida.aumentar_cantidad("2")


def test_esta_vencida():
    comida = Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
    )

    assert comida.esta_vencida(date(2026, 12, 9)) is False
    assert comida.esta_vencida(date(2026, 12, 10)) is False
    assert comida.esta_vencida(date(2026, 12, 11)) is True

    sin_vencimiento = Comida.crear(nombre="Arroz", cantidad=1)
    assert sin_vencimiento.esta_vencida(date(2030, 1, 1)) is False


def test_combinar_con_suma_cantidades_y_conserva_la_fecha_mas_proxima():
    primera = Fruta.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
    )
    segunda = Fruta.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 15),
        cantidad=1,
    )

    primera.combinar_con(segunda)

    assert primera.get_cantidad() == 4
    assert primera.get_fecha_vencimiento() == date(2026, 12, 10)


def test_combinar_con_toma_la_fecha_mas_proxima_incluso_si_viene_despues():
    antigua = Fruta.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
    )
    nueva = Fruta.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 15),
        cantidad=1,
    )

    nueva.combinar_con(antigua)

    assert nueva.get_fecha_vencimiento() == date(2026, 12, 10)


def test_combinar_con_rechaza_comidas_distintas():
    manzana = Fruta.crear(nombre="Manzanas", cantidad=3)
    pera = Fruta.crear(nombre="Peras", cantidad=1)
    carne_llamada_manzana = Carne.crear(nombre="Manzanas", cantidad=1)

    with pytest.raises(ComidasDistintasError):
        manzana.combinar_con(pera)

    with pytest.raises(ComidasDistintasError):
        manzana.combinar_con(carne_llamada_manzana)


def test_estimar_vencimiento_congelado_suma_meses_y_ajusta_el_dia_del_mes():
    assert estimar_vencimiento(
        TipoComida.CARNE,
        MedioConservacion.CONGELADA,
        fecha_desde=date(2026, 12, 31),
    ) == date(2027, 4, 30)


def test_cambiar_de_medio_recalcula_solo_la_fecha_estimada():
    fruta = Fruta.crear(nombre="Manzanas", cantidad=1)
    vencimiento_en_heladera = fruta.get_fecha_vencimiento()

    fruta.actualizar_vencimiento_estimado(MedioConservacion.CONGELADA)

    assert fruta.get_fecha_vencimiento() > vencimiento_en_heladera
    assert fruta.get_fecha_es_estimada() is True

    explicita = Fruta.crear(
        nombre="Peras",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=1,
    )
    explicita.actualizar_vencimiento_estimado(MedioConservacion.CONGELADA)

    assert explicita.get_fecha_vencimiento() == date(2026, 12, 10)
    assert explicita.get_fecha_es_estimada() is False
