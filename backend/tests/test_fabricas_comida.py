"""Tests de la fábrica compartida por la API y la web."""

from datetime import date

import pytest

from app.adaptadores.fabricas_comida import fabricar_comida
from app.domain.comidas import (
    Carne,
    Comida,
    Fruta,
    Lacteo,
    Pasta,
    Pescado,
    TipoComida,
    Verdura,
)
from app.domain.comidas.catalogo import CAMPO_EXTRA_POR_TIPO, CLASES_POR_TIPO
from app.infraestructura.mapper import comida_a_datos, datos_a_comida

TIPOS_Y_CLASES = [
    (TipoComida.CARNE, Carne),
    (TipoComida.PESCADO, Pescado),
    (TipoComida.FRUTA, Fruta),
    (TipoComida.VERDURA, Verdura),
    (TipoComida.PASTA, Pasta),
    (TipoComida.LACTEO, Lacteo),
    (TipoComida.OTRO, Comida),
]


def test_el_catalogo_cubre_todos_los_tipos():
    assert set(CLASES_POR_TIPO) == set(TipoComida)


@pytest.mark.parametrize(("tipo", "clase"), TIPOS_Y_CLASES)
def test_la_fabrica_cubre_todos_los_tipos(tipo, clase):
    comida = fabricar_comida(
        tipo,
        nombre="Prueba",
        cantidad=1,
        origen="mar",
        temporada="otoño",
    )

    assert isinstance(comida, clase)
    assert comida.get_tipo() is tipo


def test_la_fabrica_pasa_el_origen_solo_al_pescado():
    pescado = fabricar_comida(
        TipoComida.PESCADO, nombre="Merluza", cantidad=1, origen="mar"
    )
    otro = fabricar_comida(TipoComida.OTRO, nombre="Arroz", cantidad=1, origen="mar")

    assert pescado.get_origen() == "mar"
    assert not hasattr(otro, "get_origen")


def test_la_fabrica_pasa_la_temporada_solo_a_frutas_y_verduras():
    fruta = fabricar_comida(
        TipoComida.FRUTA, nombre="Manzanas", cantidad=1, temporada="otoño"
    )
    verdura = fabricar_comida(
        TipoComida.VERDURA, nombre="Espinacas", cantidad=1, temporada="primavera"
    )

    assert fruta.get_temporada() == "otoño"
    assert verdura.get_temporada() == "primavera"


def test_la_fabrica_respeta_la_fecha_recibida():
    vencimiento = date(2027, 1, 15)
    comida = fabricar_comida(
        TipoComida.CARNE, nombre="Bife", cantidad=1, fecha_vencimiento=vencimiento
    )

    assert comida.get_fecha_vencimiento() == vencimiento
    assert comida.get_fecha_es_estimada() is False


@pytest.mark.parametrize(("tipo", "clase"), TIPOS_Y_CLASES)
def test_el_catalogo_sobrevive_a_guardar_y_cargar(tipo, clase):
    comida = fabricar_comida(
        tipo,
        nombre="Prueba",
        cantidad=2,
        origen="mar",
        temporada="otoño",
    )
    datos = comida_a_datos(comida)
    restaurada = datos_a_comida(datos)

    assert isinstance(restaurada, clase)
    assert restaurada.get_tipo() is tipo
    assert restaurada.get_nombre() == "Prueba"
    assert restaurada.get_cantidad() == 2

    campo = CAMPO_EXTRA_POR_TIPO.get(tipo)
    assert (campo in datos) is (campo is not None)
    if campo is not None:
        assert getattr(restaurada, f"get_{campo}")() == datos[campo]
