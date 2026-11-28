"""Tests de Persona: el responsable de una tarea."""

import pytest

from app.domain.errores import NombreInvalidoError
from app.domain.tareas.persona import Persona


def test_crear_persona_limpia_el_nombre_y_lo_expone():
    persona = Persona.crear(nombre="  Ana  ")

    assert persona.get_nombre() == "Ana"


def test_crear_persona_valida_el_nombre():
    with pytest.raises(NombreInvalidoError):
        Persona.crear(nombre="   ")

    with pytest.raises(NombreInvalidoError):
        Persona.crear(nombre=123)

    with pytest.raises(NombreInvalidoError):
        Persona(123)
