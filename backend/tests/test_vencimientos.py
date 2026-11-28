"""Tests de las reglas de vencimiento compartidas por comidas y tareas."""

from datetime import date

from app.domain.comidas import Carne, Comida
from app.domain.heladera import Heladera
from app.domain.tareas import EstadoTarea, ListaDeTareas, Tarea

HOY = date(2026, 11, 28)


def test_dias_restantes_cuenta_el_dia_del_vencimiento_como_cero():
    comida = Carne.crear(
        nombre="Bife", cantidad=1, fecha_vencimiento=date(2026, 12, 1)
    )

    assert comida.dias_para_vencer(HOY) == 3
    assert comida.dias_para_vencer(date(2026, 12, 1)) == 0
    assert comida.esta_vencida(date(2026, 12, 1)) is False
    assert comida.dias_para_vencer(date(2026, 12, 2)) == -1
    assert comida.esta_vencida(date(2026, 12, 2)) is True


def test_comida_sin_fecha_no_tiene_dias_restantes():
    estimada = Carne.crear(nombre="Bife", cantidad=1)

    assert estimada.get_fecha_vencimiento() is not None  # la estima el sistema
    assert estimada.dias_para_vencer(HOY) is not None

    sin_fecha = Comida.crear(nombre="Arroz", cantidad=1)
    assert sin_fecha.dias_para_vencer(HOY) is None
    assert sin_fecha.esta_vencida(HOY) is False


def test_tarea_con_fecha_limite_expone_sus_dias():
    tarea = Tarea.crear(
        nombre="Barrer", fecha_limite=date(2026, 11, 27)
    )

    assert tarea.dias_para_vencer(HOY) == -1
    assert tarea.esta_vencida(HOY) is True

    tarea.cambiar_estado(EstadoTarea.HECHA)
    assert tarea.dias_para_vencer(HOY) == -1
    assert tarea.esta_vencida(HOY) is False


def test_tarea_sin_fecha_no_tiene_dias_restantes():
    tarea = Tarea.crear(nombre="Barrer")

    assert tarea.dias_para_vencer(HOY) is None
    assert tarea.esta_vencida(HOY) is False


def test_comidas_se_ordenan_por_vencimiento_sin_cambiar_la_lista_original():
    heladera = Heladera()
    lejana = Carne.crear(nombre="Lejana", cantidad=1, fecha_vencimiento=date(2026, 12, 20))
    vencida = Carne.crear(nombre="Vencida", cantidad=1, fecha_vencimiento=date(2026, 11, 20))
    sin_fecha = Comida.crear(nombre="Sin fecha", cantidad=1)
    proxima = Carne.crear(nombre="Próxima", cantidad=1, fecha_vencimiento=date(2026, 11, 30))
    otra_sin_fecha = Comida.crear(nombre="Otra sin fecha", cantidad=1)
    for comida in (lejana, sin_fecha, vencida, proxima, otra_sin_fecha):
        heladera.agregar_comida(comida)

    assert heladera.get_comidas_ordenadas_por_vencimiento() == [
        vencida,
        proxima,
        lejana,
        sin_fecha,
        otra_sin_fecha,
    ]
    assert heladera.get_comidas() == [lejana, sin_fecha, vencida, proxima, otra_sin_fecha]


def test_tareas_se_ordenan_por_fecha_limite_sin_cambiar_la_lista_original():
    lista = ListaDeTareas()
    sin_fecha = Tarea.crear(nombre="Sin fecha")
    lejana = Tarea.crear(nombre="Lejana", fecha_limite=date(2026, 12, 20))
    vencida = Tarea.crear(nombre="Vencida", fecha_limite=date(2026, 11, 20))
    proxima = Tarea.crear(nombre="Próxima", fecha_limite=date(2026, 11, 30))
    hecha = Tarea.crear(
        nombre="Hecha hace tiempo",
        fecha_limite=date(2026, 11, 1),
        estado=EstadoTarea.HECHA,
    )
    for tarea in (sin_fecha, lejana, vencida, proxima, hecha):
        lista.agregar_tarea(tarea)

    assert lista.get_tareas_ordenadas_por_vencimiento() == [
        hecha,
        vencida,
        proxima,
        lejana,
        sin_fecha,
    ]
    assert lista.get_tareas() == [sin_fecha, lejana, vencida, proxima, hecha]
