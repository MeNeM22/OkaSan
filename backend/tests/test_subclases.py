"""Tests de las clases hijas de Comida y su uso dentro de Heladera."""

from datetime import date

import pytest

from app.domain.carne import Carne
from app.domain.comida import Comida, TipoComida
from app.domain.errores import CantidadInvalidaError, NombreInvalidoError
from app.domain.fruta import Fruta
from app.domain.heladera import Heladera
from app.domain.pescado import Pescado
from app.domain.verdura import Verdura


def test_carne_fija_su_tipo_y_expone_sus_datos():
    vencimiento = date(2026, 12, 2)

    bife = Carne.crear(
        nombre="Bife de chorizo",
        fecha_vencimiento=vencimiento,
        cantidad=1,
        corte="bife de chorizo",
    )

    assert isinstance(bife, Comida)
    assert bife.get_tipo() is TipoComida.CARNE
    assert bife.get_nombre() == "Bife de chorizo"
    assert bife.get_fecha_vencimiento() == vencimiento
    assert bife.get_cantidad() == 1
    assert bife.get_corte() == "bife de chorizo"
    assert bife.get_dias_conservacion_recomendados() == 3


def test_pescado_fija_su_tipo_y_expone_sus_datos():
    pescado = Pescado.crear(
        nombre="Merluza",
        fecha_vencimiento=date(2026, 12, 2),
        cantidad=2,
        origen="mar",
    )

    assert pescado.get_tipo() is TipoComida.PESCADO
    assert pescado.get_origen() == "mar"
    assert pescado.get_dias_conservacion_recomendados() == 2


def test_fruta_fija_su_tipo_y_expone_sus_datos():
    fruta = Fruta.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
        temporada="otoño",
    )

    assert fruta.get_tipo() is TipoComida.FRUTA
    assert fruta.get_temporada() == "otoño"
    assert fruta.get_dias_conservacion_recomendados() == 7


def test_verdura_fija_su_tipo_y_expone_sus_datos():
    verdura = Verdura.crear(
        nombre="Espinacas",
        fecha_vencimiento=date(2026, 12, 8),
        cantidad=1,
        temporada="invierno",
    )

    assert verdura.get_tipo() is TipoComida.VERDURA
    assert verdura.get_temporada() == "invierno"
    assert verdura.get_dias_conservacion_recomendados() == 5


def test_las_subclases_mantienen_las_validaciones_de_comida():
    with pytest.raises(NombreInvalidoError):
        Carne.crear(
            nombre="   ",
            fecha_vencimiento=None,
            cantidad=1,
        )

    with pytest.raises(CantidadInvalidaError):
        Pescado.crear(
            nombre="Merluza",
            fecha_vencimiento=None,
            cantidad=0,
        )


def test_combinar_con_conserva_la_subclase_y_sus_datos():
    primera = Carne.crear(
        nombre="Bife de chorizo",
        fecha_vencimiento=date(2026, 12, 2),
        cantidad=1,
        corte="bife de chorizo",
    )
    segunda = Carne.crear(
        nombre="Bife de chorizo",
        fecha_vencimiento=date(2026, 12, 4),
        cantidad=2,
        corte="bife de chorizo",
    )

    misma_comida = primera
    primera.combinar_con(segunda)

    assert primera is misma_comida
    assert isinstance(primera, Carne)
    assert primera.get_corte() == "bife de chorizo"
    assert primera.get_cantidad() == 3
    assert primera.get_fecha_vencimiento() == date(2026, 12, 2)


def test_la_heladera_guarda_y_busca_subclases():
    heladera = Heladera()
    heladera.agregar_comida(
        Carne.crear(
            nombre="Bife de chorizo",
            fecha_vencimiento=date(2026, 12, 2),
            cantidad=1,
            corte="bife de chorizo",
        )
    )

    encontrada = heladera.get_comida_por_nombre("  bife de chorizo ")

    assert isinstance(encontrada, Carne)
    assert encontrada.get_tipo() is TipoComida.CARNE
