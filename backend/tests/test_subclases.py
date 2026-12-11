"""Tests de las clases hijas de Comida y su uso dentro de los contenedores."""

from datetime import date

import pytest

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
from app.domain.errores import (
    CantidadInvalidaError,
    DatoOpcionalInvalidoError,
    NombreInvalidoError,
)
from app.domain.heladera import Heladera


def test_carne_fija_su_tipo_y_su_conservacion():
    vencimiento = date(2026, 12, 2)
    bife = Carne.crear(
        nombre="Bife de chorizo",
        fecha_vencimiento=vencimiento,
        cantidad=1,
    )

    assert isinstance(bife, Comida)
    assert bife.get_tipo() is TipoComida.CARNE
    assert bife.get_nombre() == "Bife de chorizo"
    assert bife.get_fecha_vencimiento() == vencimiento
    assert bife.get_cantidad() == 1
    assert bife.get_dias_conservacion_recomendados() == 3
    assert bife.get_meses_conservacion_recomendados() == 4


def test_pescado_fija_su_tipo_y_expone_su_origen():
    pescado = Pescado.crear(
        nombre="Merluza",
        fecha_vencimiento=date(2026, 12, 2),
        cantidad=2,
        origen="mar",
    )

    assert pescado.get_tipo() is TipoComida.PESCADO
    assert pescado.get_origen() == "mar"
    assert pescado.get_dias_conservacion_recomendados() == 1
    assert pescado.get_meses_conservacion_recomendados() == 3


def test_fruta_fija_su_tipo_y_expone_su_temporada():
    fruta = Fruta.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
        temporada="otoño",
    )

    assert fruta.get_tipo() is TipoComida.FRUTA
    assert fruta.get_temporada() == "otoño"
    assert fruta.get_dias_conservacion_recomendados() == 7
    assert fruta.get_meses_conservacion_recomendados() == 8


def test_verdura_fija_su_tipo_y_expone_su_temporada():
    verdura = Verdura.crear(
        nombre="Espinacas",
        fecha_vencimiento=date(2026, 12, 8),
        cantidad=1,
        temporada="invierno",
    )

    assert verdura.get_tipo() is TipoComida.VERDURA
    assert verdura.get_temporada() == "invierno"
    assert verdura.get_dias_conservacion_recomendados() == 5
    assert verdura.get_meses_conservacion_recomendados() == 8


def test_pasta_y_lacteo_fijan_su_tipo():
    pasta = Pasta.crear(nombre="Fideos", cantidad=1)
    lacteo = Lacteo.crear(nombre="Leche", cantidad=1)

    assert pasta.get_tipo() is TipoComida.PASTA
    assert lacteo.get_tipo() is TipoComida.LACTEO


def test_no_se_pueden_crear_comidas_con_datos_opcionales_invalidos():
    with pytest.raises(DatoOpcionalInvalidoError):
        Fruta.crear(nombre="Manzanas", cantidad=1, temporada=123)

    with pytest.raises(DatoOpcionalInvalidoError):
        Fruta("Manzanas", None, 1, _extra=123)

    with pytest.raises(DatoOpcionalInvalidoError):
        Verdura.crear(nombre="Espinacas", cantidad=1, temporada=123)

    with pytest.raises(DatoOpcionalInvalidoError):
        Pescado.crear(nombre="Merluza", cantidad=1, origen=123)

    with pytest.raises(DatoOpcionalInvalidoError):
        Fruta.restaurar(nombre="Manzanas", fecha_vencimiento=None, cantidad=1, temporada=123)

    with pytest.raises(DatoOpcionalInvalidoError):
        Pescado.restaurar(nombre="Merluza", fecha_vencimiento=None, cantidad=1, origen=123)


def test_las_subclases_mantienen_las_validaciones_de_comida():
    with pytest.raises(NombreInvalidoError):
        Carne.crear(nombre="   ", cantidad=1)

    with pytest.raises(CantidadInvalidaError):
        Pescado.crear(nombre="Merluza", cantidad=0)


def test_las_subclases_estiman_su_vencimiento_en_heladera():
    carne = Carne.crear(nombre="Bife", cantidad=1)

    assert carne.get_fecha_es_estimada() is True
    assert carne.get_tipo() is TipoComida.CARNE


def test_combinar_con_conserva_la_subclase_y_sus_datos():
    primera = Carne.crear(
        nombre="Bife de chorizo",
        fecha_vencimiento=date(2026, 12, 2),
        cantidad=1,
    )
    segunda = Carne.crear(
        nombre="Bife de chorizo",
        fecha_vencimiento=date(2026, 12, 4),
        cantidad=2,
    )

    misma_comida = primera
    primera.combinar_con(segunda)

    assert primera is misma_comida
    assert isinstance(primera, Carne)
    assert primera.get_tipo() is TipoComida.CARNE
    assert primera.get_cantidad() == 3
    assert primera.get_fecha_vencimiento() == date(2026, 12, 2)


def test_la_heladera_guarda_y_busca_subclases():
    heladera = Heladera()
    heladera.agregar_comida(
        Carne.crear(
            nombre="Bife de chorizo",
            fecha_vencimiento=date(2026, 12, 2),
            cantidad=1,
        )
    )

    encontrada = heladera.get_comida_por_nombre("  bife de chorizo ")

    assert isinstance(encontrada, Carne)
    assert encontrada.get_tipo() is TipoComida.CARNE
