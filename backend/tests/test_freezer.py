"""Tests de Freezer: comida congelada y traslado entre contenedores."""

from datetime import date

import pytest

from app.domain.comidas import (
    Carne,
    Fruta,
    MedioConservacion,
    TipoComida,
    estimar_vencimiento,
)
from app.domain.comidas.unidad import Unidad
from app.domain.errores import (
    ComidaEnUsoError,
    ComidaNoEncontradaError,
    ComidasDistintasError,
)
from app.domain.freezer import Freezer
from app.domain.heladera import Heladera


def test_freezer_guarda_y_estima_el_vencimiento_en_meses():
    freezer = Freezer()
    bife = Carne.crear(nombre="Bife de chorizo", cantidad=2)

    freezer.agregar_comida(bife)

    assert freezer.get_comidas() == [bife]
    assert freezer.medio is MedioConservacion.CONGELADA
    assert bife.get_fecha_es_estimada() is True
    assert bife.get_fecha_vencimiento() == estimar_vencimiento(
        TipoComida.CARNE, MedioConservacion.CONGELADA
    )


def test_freezer_respeta_la_fecha_puesta_por_el_usuario():
    vencimiento = date(2027, 1, 15)
    bife = Carne.crear(nombre="Bife", fecha_vencimiento=vencimiento, cantidad=1)

    Freezer().agregar_comida(bife)

    assert bife.get_fecha_vencimiento() == vencimiento
    assert bife.get_fecha_es_estimada() is False


def test_agregar_misma_comida_congelada_suma_en_el_mismo_objeto():
    freezer = Freezer()
    primera = Carne.crear(nombre="Bife", cantidad=3)
    freezer.agregar_comida(primera)
    freezer.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))

    assert freezer.get_comidas() == [primera]
    assert primera.get_cantidad() == 4


def test_agregar_nombre_con_espacios_intermedios_suma_la_cantidad():
    freezer = Freezer()
    vacio = Carne.crear(nombre="Vacio", cantidad=2)
    freezer.agregar_comida(vacio)
    freezer.agregar_comida(Carne.crear(nombre="Va cio", cantidad=1))

    assert freezer.get_comidas() == [vacio]
    assert vacio.get_cantidad() == 3
    assert freezer.get_comida_por_nombre("VA CIO") is vacio


def test_no_permite_la_misma_comida_en_dos_contenedores():
    bife = Carne.crear(nombre="Bife", cantidad=1)
    heladera = Heladera()
    heladera.agregar_comida(bife)
    vencimiento_en_heladera = bife.get_fecha_vencimiento()

    with pytest.raises(ComidaEnUsoError):
        Freezer().agregar_comida(bife)

    assert bife.get_fecha_vencimiento() == vencimiento_en_heladera
    assert heladera.get_comidas() == [bife]


def test_combinar_no_cambia_la_fecha_de_la_comida_entrante():
    freezer = Freezer()
    freezer.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    entrante = Carne.crear(nombre="Bife", cantidad=1)
    fecha_entrante = entrante.get_fecha_vencimiento()

    freezer.agregar_comida(entrante)

    assert entrante.get_fecha_vencimiento() == fecha_entrante
    assert freezer.get_comidas()[0].get_cantidad() == 2


def test_mover_libera_la_comida_del_contenedor_anterior():
    heladera = Heladera()
    freezer = Freezer()
    bife = Carne.crear(nombre="Bife", cantidad=1)
    heladera.agregar_comida(bife)
    heladera.mover_comida("Bife", freezer)

    with pytest.raises(ComidaEnUsoError):
        heladera.agregar_comida(bife)


def test_mover_de_heladera_a_freezer_recalcula_el_vencimiento():
    heladera = Heladera()
    freezer = Freezer()
    manzanas = Fruta.crear(nombre="Manzanas", cantidad=3)
    heladera.agregar_comida(manzanas)
    vencimiento_en_heladera = manzanas.get_fecha_vencimiento()

    movida = heladera.mover_comida("  manzanas ", freezer)

    assert movida is manzanas
    assert heladera.get_comidas() == []
    assert freezer.get_comidas() == [manzanas]
    assert movida.get_fecha_vencimiento() > vencimiento_en_heladera
    assert movida.get_fecha_es_estimada() is True


def test_mover_de_freezer_a_heladera_tambien_recalcula():
    freezer = Freezer()
    heladera = Heladera()
    bife = Carne.crear(nombre="Bife", cantidad=1)
    freezer.agregar_comida(bife)
    vencimiento_congelado = bife.get_fecha_vencimiento()

    freezer.mover_comida("Bife", heladera)

    assert heladera.get_comidas() == [bife]
    assert bife.get_fecha_vencimiento() < vencimiento_congelado
    assert bife.get_fecha_es_estimada() is True


def test_mover_a_un_destino_que_ya_tiene_la_comida_suma_la_cantidad():
    heladera = Heladera()
    freezer = Freezer()
    bife_heladera = Carne.crear(nombre="Bife", cantidad=1)
    bife_congelado = Carne.crear(nombre="Bife", cantidad=2)
    heladera.agregar_comida(bife_heladera)
    freezer.agregar_comida(bife_congelado)

    heladera.mover_comida("Bife", freezer)

    assert heladera.get_comidas() == []
    assert freezer.get_comidas() == [bife_congelado]
    assert bife_congelado.get_cantidad() == 3


def test_mover_a_un_destino_que_ya_tiene_la_comida_no_usa_la_fecha_del_medio_anterior():
    heladera = Heladera()
    freezer = Freezer()
    heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    freezer.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    en_freezer = freezer.get_comida_por_nombre("Bife")
    fecha_congelada = en_freezer.get_fecha_vencimiento()

    heladera.mover_comida("Bife", freezer)

    assert en_freezer.get_cantidad() == 2
    assert en_freezer.get_fecha_vencimiento() == fecha_congelada
    assert en_freezer.get_fecha_es_estimada() is True


def test_mover_no_pierde_la_comida_si_el_tipo_choca_en_el_destino():
    heladera = Heladera()
    freezer = Freezer()
    heladera.agregar_comida(Carne.crear(nombre="Manzanas", cantidad=1))
    freezer.agregar_comida(Fruta.crear(nombre="Manzanas", cantidad=1))

    with pytest.raises(ComidasDistintasError):
        heladera.mover_comida("Manzanas", freezer)

    assert len(heladera.get_comidas()) == 1
    assert len(freezer.get_comidas()) == 1


def test_mover_con_otra_unidad_no_pierde_la_comida():
    heladera = Heladera()
    freezer = Freezer()
    bife = Carne.crear(nombre="Bife", cantidad=3)
    heladera.agregar_comida(bife)
    freezer.agregar_comida(
        Carne.crear(nombre="Bife", cantidad=500, unidad=Unidad.GRAMOS)
    )

    with pytest.raises(ComidasDistintasError, match="otra unidad"):
        heladera.mover_comida("Bife", freezer)

    assert heladera.get_comida_por_nombre("Bife") is bife
    assert bife.get_cantidad() == 3
    assert freezer.get_comida_por_nombre("Bife").get_cantidad() == 500

    # Después del rechazo, la comida todavía se puede mover a otro lado.
    otro_destino = Freezer()
    heladera.mover_comida("Bife", otro_destino)

    assert heladera.get_comidas() == []
    assert otro_destino.get_comida_por_nombre("Bife") is bife


def test_mover_al_mismo_contenedor_no_pierde_la_comida():
    heladera = Heladera()
    bife = Carne.crear(nombre="Bife", cantidad=2)
    heladera.agregar_comida(bife)

    assert heladera.mover_comida("Bife", heladera) is bife
    assert heladera.get_comidas() == [bife]
    assert bife.get_cantidad() == 2


def test_mover_comida_inexistente():
    with pytest.raises(ComidaNoEncontradaError):
        Heladera().mover_comida("Bife", Freezer())


def test_freezer_busca_quita_y_no_expone_la_lista_interna():
    freezer = Freezer()
    bife = Carne.crear(nombre="Bife", cantidad=1)
    freezer.agregar_comida(bife)

    assert freezer.get_comida_por_nombre("  bife ") is bife
    assert freezer.get_comida_por_nombre("Merluza") is None

    copia = freezer.get_comidas()
    copia.clear()
    assert freezer.get_comidas() == [bife]

    assert freezer.quitar_comida("Bife") is bife
    assert freezer.get_comidas() == []
