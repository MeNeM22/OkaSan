"""Tests de Estado: la foto del hogar siempre se construye válida."""

import pytest

from app.domain.errores import ObjetoInvalidoError
from app.domain.freezer import Freezer
from app.estado import Estado


def test_estado_por_defecto_es_valido():
    estado = Estado()

    assert estado.heladera.get_comidas() == []
    assert estado.freezer.get_comidas() == []
    assert estado.tareas.get_tareas() == []


def test_no_se_puede_crear_estado_con_contenedores_invalidos():
    with pytest.raises(ObjetoInvalidoError):
        Estado(heladera="heladera")

    with pytest.raises(ObjetoInvalidoError):
        Estado(freezer="freezer")

    with pytest.raises(ObjetoInvalidoError):
        Estado(heladera=Freezer())


def test_no_se_puede_crear_estado_con_tareas_invalidas():
    with pytest.raises(ObjetoInvalidoError):
        Estado(tareas=[])
