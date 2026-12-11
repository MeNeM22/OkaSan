"""Tests de Aparato: nombre, id y compartimientos de cada equipo del hogar."""

import pytest

from app.domain.aparato import Aparato
from app.domain.comidas import Carne
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.errores import NombreInvalidoError, ObjetoInvalidoError


def test_un_aparato_puede_tener_frio_y_freezer():
    aparato = Aparato.crear("Heladera cocina")

    assert aparato.get_nombre() == "Heladera cocina"
    assert aparato.get_medios() == (
        MedioConservacion.REFRIGERADA,
        MedioConservacion.CONGELADA,
    )
    assert aparato.descripcion() == "Frío y freezer"


def test_un_aparato_puede_ser_solo_freezer():
    aparato = Aparato.crear("Freezer garage", frio=False)

    assert aparato.get_medios() == (MedioConservacion.CONGELADA,)
    assert aparato.descripcion() == "Solo freezer"


def test_un_aparato_puede_ser_solo_heladera():
    aparato = Aparato.crear("Heladera chica", freezer=False)

    assert aparato.get_medios() == (MedioConservacion.REFRIGERADA,)
    assert aparato.descripcion() == "Solo frío"


def test_un_aparato_necesita_al_menos_un_compartimiento():
    with pytest.raises(ObjetoInvalidoError):
        Aparato.crear("Vacío", frio=False, freezer=False)


def test_el_nombre_no_puede_estar_vacio():
    with pytest.raises(NombreInvalidoError):
        Aparato.crear("   ")

    with pytest.raises(NombreInvalidoError):
        Aparato.crear("Heladera " * 10)


def test_renombrar_recorta_el_nombre():
    aparato = Aparato.crear("Heladera")

    aparato.renombrar("  Heladera cocina  ")

    assert aparato.get_nombre() == "Heladera cocina"


def test_el_id_se_conserva_al_renombrar():
    aparato = Aparato.crear("Heladera", id="abcdef12")

    aparato.renombrar("Heladera cocina")

    assert aparato.get_id() == "abcdef12"


def test_pedir_un_compartimiento_que_no_tiene_falla():
    aparato = Aparato.crear("Freezer garage", frio=False)

    with pytest.raises(ObjetoInvalidoError, match="no tiene"):
        aparato.get_contenedor(MedioConservacion.REFRIGERADA)


def test_cada_compartimiento_guarda_sus_comidas():
    aparato = Aparato.crear("Heladera cocina")
    bife = Carne.crear(nombre="Bife", cantidad=1)

    aparato.get_contenedor(MedioConservacion.REFRIGERADA).agregar_comida(bife)

    assert aparato.cantidad_comidas() == 1
    assert aparato.esta_vacio() is False
    assert aparato.get_contenedor(MedioConservacion.CONGELADA).get_comidas() == []
