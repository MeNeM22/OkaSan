"""Tests de Heladera: qué guarda y cómo se comporta al repetir comida."""

from datetime import date

import pytest

from app.domain.comidas.carne import Carne
from app.domain.comidas.comida import Comida
from app.domain.errores import (
    ComidaEnUsoError,
    ComidaNoEncontradaError,
    ComidasDistintasError,
    ObjetoInvalidoError,
)
from app.domain.heladera import Heladera


def hacer_comida(
    nombre: str = "Manzanas",
    fecha_vencimiento: date | None = date(2026, 12, 10),
    cantidad: int = 3,
) -> Comida:
    return Comida.crear(
        nombre=nombre,
        fecha_vencimiento=fecha_vencimiento,
        cantidad=cantidad,
    )


def test_agregar_y_listar_comidas():
    heladera = Heladera()
    manzanas = hacer_comida()
    costillas = Carne.crear(nombre="Costillas", cantidad=1)

    heladera.agregar_comida(manzanas)
    heladera.agregar_comida(costillas)

    assert heladera.get_comidas() == [manzanas, costillas]


def test_agregar_misma_comida_aumenta_la_cantidad():
    heladera = Heladera()
    primera = hacer_comida(cantidad=3, fecha_vencimiento=date(2026, 12, 10))
    heladera.agregar_comida(primera)
    heladera.agregar_comida(hacer_comida(cantidad=1, fecha_vencimiento=date(2026, 12, 15)))

    comidas = heladera.get_comidas()

    assert len(comidas) == 1
    assert comidas[0] is primera  # sigue siendo el mismo objeto, no uno nuevo
    assert comidas[0].get_cantidad() == 4
    assert comidas[0].get_fecha_vencimiento() == date(2026, 12, 10)


def test_no_permite_agregar_la_misma_comida_dos_veces():
    heladera = Heladera()
    manzanas = hacer_comida()
    heladera.agregar_comida(manzanas)

    with pytest.raises(ComidaEnUsoError):
        heladera.agregar_comida(manzanas)

    assert manzanas.get_cantidad() == 3


def test_no_combina_comidas_con_el_mismo_nombre_pero_tipo_distinto():
    heladera = Heladera()
    heladera.agregar_comida(hacer_comida(nombre="Manzanas"))

    with pytest.raises(ComidasDistintasError):
        heladera.agregar_comida(Carne.crear(nombre="Manzanas", cantidad=1))


def test_buscar_por_nombre_ignora_mayusculas_y_espacios():
    heladera = Heladera()
    manzanas = hacer_comida()
    heladera.agregar_comida(manzanas)

    assert heladera.get_comida_por_nombre("  manzanas ") == manzanas
    assert heladera.get_comida_por_nombre("peras") is None


def test_quitar_comida_devuelve_lo_quitado_y_luego_no_esta():
    heladera = Heladera()
    manzanas = hacer_comida()
    heladera.agregar_comida(manzanas)

    assert heladera.quitar_comida("Manzanas") == manzanas
    assert heladera.get_comidas() == []

    with pytest.raises(ComidaNoEncontradaError):
        heladera.quitar_comida("Manzanas")


def test_no_se_pueden_agregar_objetos_que_no_sean_comidas():
    heladera = Heladera()

    with pytest.raises(ObjetoInvalidoError):
        heladera.agregar_comida("Manzanas")

    with pytest.raises(ObjetoInvalidoError):
        heladera.restaurar_comida("Manzanas")

    assert heladera.get_comidas() == []


def test_no_se_puede_mover_comida_a_un_destino_que_no_sea_contenedor():
    heladera = Heladera()
    heladera.agregar_comida(hacer_comida())

    with pytest.raises(ObjetoInvalidoError):
        heladera.mover_comida("Manzanas", "freezer")

    assert heladera.get_comidas()[0].get_nombre() == "Manzanas"


def test_get_comidas_no_expone_la_lista_interna():
    heladera = Heladera()
    manzanas = hacer_comida()
    heladera.agregar_comida(manzanas)

    copia = heladera.get_comidas()
    copia.clear()

    assert heladera.get_comidas() == [manzanas]
