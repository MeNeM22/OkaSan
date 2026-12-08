"""Tests de Tarea: estados, responsable y fecha límite."""

from datetime import date

import pytest

from app.domain.errores import (
    EstadoInvalidoError,
    FechaLimiteInvalidaError,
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


def test_no_se_puede_crear_tarea_con_nombre_no_texto():
    with pytest.raises(NombreInvalidoError):
        Tarea.crear(nombre=123)

    with pytest.raises(NombreInvalidoError):
        Tarea(123, "pendiente", None, None)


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


def test_la_fecha_limite_debe_ser_una_fecha():
    with pytest.raises(FechaLimiteInvalidaError):
        Tarea.crear(nombre="Barrer", fecha_limite="2026-12-01")


def test_cambiar_nombre_conserva_el_resto_de_la_tarea():
    ana = Persona.crear(nombre="Ana")
    tarea = Tarea.crear(nombre="Barrer", responsable=ana, fecha_limite=date(2026, 12, 1))

    tarea.cambiar_nombre("  Barrer el patio  ")

    assert tarea.get_nombre() == "Barrer el patio"
    assert tarea.get_responsable() is ana
    assert tarea.get_fecha_limite() == date(2026, 12, 1)

    with pytest.raises(NombreInvalidoError):
        tarea.cambiar_nombre("   ")


def test_cambiar_fecha_limite_pone_y_quita_la_fecha():
    tarea = Tarea.crear(nombre="Barrer")

    tarea.cambiar_fecha_limite(date(2026, 12, 1))
    assert tarea.get_fecha_limite() == date(2026, 12, 1)

    tarea.cambiar_fecha_limite(None)
    assert tarea.get_fecha_limite() is None

    with pytest.raises(FechaLimiteInvalidaError):
        tarea.cambiar_fecha_limite("2026-12-01")


def test_esta_vencida_compara_con_la_fecha_que_se_le_pasa():
    hoy = date(2026, 11, 27)
    vencida = Tarea.crear(nombre="Vencida", fecha_limite=date(2026, 11, 26))
    hoy_mismo = Tarea.crear(nombre="Hoy", fecha_limite=hoy)
    futura = Tarea.crear(nombre="Futura", fecha_limite=date(2026, 11, 28))
    sin_fecha = Tarea.crear(nombre="Sin fecha")

    assert vencida.esta_vencida(hoy) is True
    assert hoy_mismo.esta_vencida(hoy) is False
    assert futura.esta_vencida(hoy) is False
    assert sin_fecha.esta_vencida(hoy) is False


def test_una_tarea_hecha_nunca_esta_vencida():
    tarea = Tarea.crear(
        nombre="Barrer",
        estado=EstadoTarea.HECHA,
        fecha_limite=date(2026, 11, 20),
    )

    assert tarea.esta_vencida(date(2026, 11, 27)) is False
