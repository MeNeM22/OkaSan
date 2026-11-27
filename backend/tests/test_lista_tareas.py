"""Tests de ListaDeTareas: alta, búsqueda, estados y responsables."""

from datetime import date

import pytest

from app.domain.errores import TareaNoEncontradaError, TareaYaExisteError
from app.domain.tareas.lista_tareas import ListaDeTareas
from app.domain.tareas.persona import Persona
from app.domain.tareas.tarea import EstadoTarea, Tarea


def test_agregar_y_listar_tareas():
    lista = ListaDeTareas()
    barrer = Tarea.crear(nombre="Barrer")
    lavar = Tarea.crear(nombre="Lavar los platos")

    lista.agregar_tarea(barrer)
    lista.agregar_tarea(lavar)

    assert lista.get_tareas() == [barrer, lavar]


def test_no_permite_dos_tareas_con_el_mismo_nombre():
    lista = ListaDeTareas()
    lista.agregar_tarea(Tarea.crear(nombre="Barrer"))

    with pytest.raises(TareaYaExisteError):
        lista.agregar_tarea(Tarea.crear(nombre="  barrer  "))


def test_buscar_por_nombre_ignora_mayusculas_y_espacios():
    lista = ListaDeTareas()
    barrer = Tarea.crear(nombre="Barrer")
    lista.agregar_tarea(barrer)

    assert lista.get_tarea_por_nombre("  BARRER ") == barrer
    assert lista.get_tarea_por_nombre("Cocinar") is None


def test_tareas_pendientes_no_incluye_las_que_estan_en_curso():
    lista = ListaDeTareas()
    barrer = Tarea.crear(nombre="Barrer")
    lista.agregar_tarea(barrer)
    lista.agregar_tarea(Tarea.crear(nombre="Lavar", estado="en_curso"))

    assert lista.tareas_pendientes() == [barrer]

    marcada = lista.marcar_como_hecha("barrer")

    assert marcada is barrer
    assert marcada.get_estado() is EstadoTarea.HECHA
    assert lista.tareas_pendientes() == []


def test_marcar_tarea_inexistente():
    with pytest.raises(TareaNoEncontradaError):
        ListaDeTareas().marcar_como_hecha("Barrer")


def test_tareas_por_responsable_compara_por_nombre():
    ana = Persona.crear(nombre="Ana")
    beto = Persona.crear(nombre="Beto")
    lista = ListaDeTareas()
    tarea_de_ana = Tarea.crear(nombre="Barrer", responsable=ana)
    lista.agregar_tarea(tarea_de_ana)
    lista.agregar_tarea(Tarea.crear(nombre="Cocinar", responsable=beto))
    lista.agregar_tarea(Tarea.crear(nombre="Lavar"))

    assert lista.get_tareas_por_responsable(ana) == [tarea_de_ana]
    assert lista.get_tareas_por_responsable(Persona.crear(nombre="ana")) == [tarea_de_ana]


def test_quitar_tarea_devuelve_lo_quitado_y_luego_no_esta():
    lista = ListaDeTareas()
    barrer = Tarea.crear(nombre="Barrer", fecha_limite=date(2026, 12, 1))
    lista.agregar_tarea(barrer)

    assert lista.quitar_tarea("Barrer") is barrer
    assert lista.get_tareas() == []

    with pytest.raises(TareaNoEncontradaError):
        lista.quitar_tarea("Barrer")


def test_get_tareas_no_expone_la_lista_interna():
    lista = ListaDeTareas()
    barrer = Tarea.crear(nombre="Barrer")
    lista.agregar_tarea(barrer)

    copia = lista.get_tareas()
    copia.clear()

    assert lista.get_tareas() == [barrer]
