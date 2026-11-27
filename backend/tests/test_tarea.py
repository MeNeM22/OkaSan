"""Tests de Tarea: estados, responsable y fecha límite."""

from datetime import date

import pytest

from app.domain.errores import (
    EstadoInvalidoError,
    NombreInvalidoError,
    ResponsableInvalidoError,
)
from app.domain.tareas.persona import Persona
from app.domain.tareas.tarea import EstadoTarea, Tarea


def test_crear_tarea_usa_valores_por_defecto():
    tarea = Tarea.crear(nombre="  Sacar la basura  ")

    assert tarea.get_nombre() == "Sacar la basura"
    assert tarea.get_estado() is EstadoTarea.PENDIENTE
    assert tarea.get_responsable() is None
    assert tarea.get_fecha_limite() is None


def test_crear_tarea_con_responsable_y_fecha_limite():
    ana = Persona.crear(nombre="Ana")
    limite = date(2026, 12, 1)

    tarea = Tarea.crear(
        nombre="Lavar los platos",
        estado="en_curso",
        responsable=ana,
        fecha_limite=limite,
    )

    assert tarea.get_estado() is EstadoTarea.EN_CURSO
    assert tarea.get_responsable() is ana
    assert tarea.get_responsable().get_nombre() == "Ana"
    assert tarea.get_fecha_limite() == limite


def test_cambiar_estado_modifica_la_misma_tarea():
    tarea = Tarea.crear(nombre="Barrer")
    misma_tarea = tarea

    tarea.cambiar_estado(EstadoTarea.HECHA)

    assert tarea is misma_tarea
    assert tarea.get_estado() is EstadoTarea.HECHA


def test_estado_invalido():
    with pytest.raises(EstadoInvalidoError):
        Tarea.crear(nombre="Barrer", estado="borrado")

    tarea = Tarea.crear(nombre="Barrer")
    with pytest.raises(EstadoInvalidoError):
        tarea.cambiar_estado("borrado")


def test_asignar_y_quitar_responsable():
    ana = Persona.crear(nombre="Ana")
    tarea = Tarea.crear(nombre="Barrer")

    tarea.asignar_responsable(ana)
    assert tarea.get_responsable() is ana

    tarea.quitar_responsable()
    assert tarea.get_responsable() is None


def test_responsable_debe_ser_persona():
    with pytest.raises(ResponsableInvalidoError):
        Tarea.crear(nombre="Barrer", responsable="Ana")

    tarea = Tarea.crear(nombre="Barrer")
    with pytest.raises(ResponsableInvalidoError):
        tarea.asignar_responsable("Ana")

    assert tarea.get_responsable() is None


def test_crear_tarea_valida_el_nombre():
    with pytest.raises(NombreInvalidoError):
        Tarea.crear(nombre="   ")
