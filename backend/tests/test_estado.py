"""Tests de Estado: la foto del hogar siempre se construye válida."""

import pytest

from app.domain.aparato import Aparato
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.errores import ObjetoInvalidoError
from app.domain.estado import Estado


def test_estado_por_defecto_tiene_un_aparato_con_frio_y_freezer():
    estado = Estado()

    [aparato] = estado.get_aparatos()
    assert aparato.get_nombre() == "Heladera"
    assert aparato.tiene(MedioConservacion.REFRIGERADA)
    assert aparato.tiene(MedioConservacion.CONGELADA)
    assert estado.heladera.get_comidas() == []
    assert estado.freezer.get_comidas() == []
    assert estado.tareas.get_tareas() == []


def test_no_se_puede_crear_estado_sin_aparatos():
    with pytest.raises(ObjetoInvalidoError):
        Estado(aparatos=[])


def test_no_se_puede_crear_estado_con_aparatos_invalidos():
    with pytest.raises(ObjetoInvalidoError):
        Estado(aparatos=["heladera"])


def test_no_se_puede_crear_estado_con_dos_aparatos_iguales():
    with pytest.raises(ObjetoInvalidoError):
        Estado(
            aparatos=[
                Aparato.crear("Heladera", id="11111111"),
                Aparato.crear("Heladera", id="11111111"),
            ]
        )


def test_no_se_puede_crear_estado_con_tareas_invalidas():
    with pytest.raises(ObjetoInvalidoError):
        Estado(tareas=[])
