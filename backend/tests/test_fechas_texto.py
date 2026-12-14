"""Tests de las fechas límite escritas en texto corto."""

from datetime import date, timedelta

import pytest

from app.controladores.web.fechas_texto import fecha_limite_legible

HOY = date(2026, 12, 7)  # lunes


@pytest.mark.parametrize(
    ("dias", "esperado"),
    [
        (None, "Sin fecha"),
        (0, "Hoy"),
        (1, "Mañana"),
        (-1, "Ayer"),
        (3, "jue 10 dic"),
        (6, "dom 13 dic"),
        (7, "14 dic"),
        (20, "27 dic"),
        (-5, "2 dic"),
    ],
)
def test_fecha_limite_legible(dias, esperado):
    fecha = None if dias is None else HOY + timedelta(days=dias)

    assert fecha_limite_legible(fecha, HOY) == esperado


def test_una_fecha_de_otro_anio_muestra_el_anio():
    assert fecha_limite_legible(date(2027, 1, 5), HOY) == "5 ene 2027"
