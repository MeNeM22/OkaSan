"""Tests de ListaDeTareas: alta, búsqueda, estados y responsables."""

from datetime import date, timedelta

import pytest

from app.domain.errores import (
    EstadoInvalidoError,
    ObjetoInvalidoError,
    TareaNoEncontradaError,
    TareaYaExisteError,
)
from app.domain.tareas.lista_tareas import DIAS_PARA_PROXIMAS, ListaDeTareas
from app.domain.tareas.persona import Persona
from app.domain.tareas.tarea import EstadoTarea, Tarea


def test_agregar_y_listar_tareas():
    lista = ListaDeTareas()
    barrer = Tarea.crear(nombre="Barrer")
    lavar = Tarea.crear(nombre="Lavar los platos")

    lista.agregar_tarea(barrer)
    lista.agregar_tarea(lavar)

    assert lista.get_tareas() == [barrer, lavar]


def test_no_se_pueden_agregar_objetos_que_no_sean_tareas():
    lista = ListaDeTareas()

    with pytest.raises(ObjetoInvalidoError):
        lista.agregar_tarea("Barrer")

    assert lista.get_tareas() == []


def test_no_permite_dos_tareas_con_el_mismo_nombre():
    lista = ListaDeTareas()
    lista.agregar_tarea(Tarea.crear(nombre="Barrer"))

    with pytest.raises(TareaYaExisteError):
        lista.agregar_tarea(Tarea.crear(nombre="  barrer  "))


def test_no_permite_dos_tareas_con_el_mismo_nombre_sin_espacios():
    lista = ListaDeTareas()
    lista.agregar_tarea(Tarea.crear(nombre="Lavar los platos"))

    with pytest.raises(TareaYaExisteError):
        lista.agregar_tarea(Tarea.crear(nombre="Lavarlosplatos"))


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


def test_renombrar_tarea_no_permite_duplicados():
    lista = ListaDeTareas()
    barrer = Tarea.crear(nombre="Barrer")
    lista.agregar_tarea(barrer)
    lista.agregar_tarea(Tarea.crear(nombre="Lavar"))

    assert lista.renombrar_tarea("barrer", "Barrer el patio") is barrer
    assert barrer.get_nombre() == "Barrer el patio"
    assert lista.get_tarea_por_nombre("Barrer") is None

    # Cambiar solo mayúsculas o espacios del mismo nombre no es duplicado.
    lista.renombrar_tarea("Lavar", "  lavar  ")
    assert lista.get_tarea_por_nombre("lavar") is not None

    with pytest.raises(TareaYaExisteError):
        lista.renombrar_tarea("Lavar", "Barrer el patio")

    with pytest.raises(TareaNoEncontradaError):
        lista.renombrar_tarea("Cocinar", "Cocinar rico")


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


def test_filtrar_por_estado_acepta_enum_y_texto_y_valida():
    lista = ListaDeTareas()
    pendiente = Tarea.crear(nombre="Barrer")
    lista.agregar_tarea(pendiente)
    lista.agregar_tarea(Tarea.crear(nombre="Lavar", estado="en_curso"))

    assert lista.get_tareas_por_estado(EstadoTarea.PENDIENTE) == [pendiente]
    assert lista.get_tareas_por_estado("en_curso")[0].get_nombre() == "Lavar"

    with pytest.raises(EstadoInvalidoError):
        lista.get_tareas_por_estado("borrado")


def test_tareas_vencidas_excluye_las_hechas_y_las_sin_fecha():
    hoy = date(2026, 11, 27)
    lista = ListaDeTareas()
    ayer = Tarea.crear(nombre="Ayer", fecha_limite=date(2026, 11, 26))
    hecha = Tarea.crear(
        nombre="Hecha tarde",
        estado=EstadoTarea.HECHA,
        fecha_limite=date(2026, 11, 1),
    )
    lista.agregar_tarea(ayer)
    lista.agregar_tarea(hecha)
    lista.agregar_tarea(Tarea.crear(nombre="Hoy", fecha_limite=hoy))
    lista.agregar_tarea(Tarea.crear(nombre="Sin fecha"))

    assert lista.tareas_vencidas(hoy) == [ayer]


def test_tareas_proximas_incluye_hoy_y_la_ventana_configurada():
    hoy = date(2026, 11, 27)
    lista = ListaDeTareas()
    en_hoy = Tarea.crear(nombre="Hoy", fecha_limite=hoy)
    en_el_limite = Tarea.crear(
        nombre="En el limite",
        fecha_limite=hoy + timedelta(days=DIAS_PARA_PROXIMAS),
    )
    vencida = Tarea.crear(nombre="Vencida", fecha_limite=date(2026, 11, 26))
    hecha = Tarea.crear(
        nombre="Hecha",
        estado=EstadoTarea.HECHA,
        fecha_limite=date(2026, 11, 28),
    )
    fuera = Tarea.crear(
        nombre="Lejana",
        fecha_limite=hoy + timedelta(days=DIAS_PARA_PROXIMAS + 1),
    )
    for tarea in (en_hoy, en_el_limite, vencida, hecha, fuera):
        lista.agregar_tarea(tarea)

    assert lista.tareas_proximas(hoy) == [en_hoy, en_el_limite]


def test_get_tareas_no_expone_la_lista_interna():
    lista = ListaDeTareas()
    barrer = Tarea.crear(nombre="Barrer")
    lista.agregar_tarea(barrer)

    copia = lista.get_tareas()
    copia.clear()

    assert lista.get_tareas() == [barrer]
