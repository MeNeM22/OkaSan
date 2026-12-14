"""Tests de las tablas que conectan medios y contenedores."""

import pytest

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.estado import Estado
from app.domain.medios import MEDIO_OPUESTO, NOMBRE_CONTENEDOR_POR_MEDIO


def test_las_tablas_cubren_todos_los_medios():
    assert set(NOMBRE_CONTENEDOR_POR_MEDIO) == set(MedioConservacion)
    assert set(MEDIO_OPUESTO) == set(MedioConservacion)


@pytest.mark.parametrize(
    ("medio", "nombre"),
    [
        (MedioConservacion.REFRIGERADA, "heladera"),
        (MedioConservacion.CONGELADA, "freezer"),
    ],
)
def test_get_contenedor_devuelve_el_del_medio(medio, nombre):
    estado = Estado()

    assert estado.get_contenedor(medio) is getattr(estado, nombre)


def test_get_contenedor_rechaza_un_medio_desconocido():
    with pytest.raises(ValueError):
        Estado().get_contenedor("tibio")


def test_el_medio_opuesto_es_su_propia_involucion():
    for medio, opuesto in MEDIO_OPUESTO.items():
        assert MEDIO_OPUESTO[opuesto] is medio
