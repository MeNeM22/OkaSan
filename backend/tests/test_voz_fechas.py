"""Tests de las fechas dichas en voz, relativas al día en que se habla."""

from datetime import date

import pytest

from app.voz.fechas import buscar_fecha, interpretar_fecha, separar_fecha

HOY = date(2026, 12, 8)  # martes


@pytest.mark.parametrize(
    ("texto", "esperada"),
    [
        ("hoy", date(2026, 12, 8)),
        ("manana", date(2026, 12, 9)),
        ("pasado manana", date(2026, 12, 10)),
        ("ayer", date(2026, 12, 7)),
        ("el viernes", date(2026, 12, 11)),
        ("para el lunes que viene", date(2026, 12, 14)),
        ("en 3 dias", date(2026, 12, 11)),
        ("en tres dias", date(2026, 12, 11)),
        ("el 10 de diciembre", date(2026, 12, 10)),
        ("10 de diciembre de 2027", date(2027, 12, 10)),
        ("el 10 del 12", date(2026, 12, 10)),
        ("el 10", date(2026, 12, 10)),
        ("10 de enero", date(2027, 1, 10)),
    ],
)
def test_interpretar_fecha(texto, esperada):
    assert interpretar_fecha(texto, HOY) == esperada


def test_el_mismo_dia_de_la_semana_salta_a_la_semana_siguiente():
    viernes = date(2026, 12, 11)

    assert interpretar_fecha("el viernes", viernes) == date(2026, 12, 18)


def test_el_dia_suelto_pasado_va_al_mes_siguiente():
    assert interpretar_fecha("el 10", date(2026, 12, 20)) == date(2027, 1, 10)


def test_una_fecha_imposible_se_ignora():
    assert interpretar_fecha("el 31 de febrero", HOY) is None


def test_sin_fecha_devuelve_none():
    assert interpretar_fecha("agrega dos yogures a la heladera", HOY) is None


def test_separar_fecha_saca_la_expresion_del_texto():
    fecha, resto = separar_fecha("limpiar el bano el viernes", HOY)

    assert fecha == date(2026, 12, 11)
    assert resto == "limpiar el bano"


def test_separar_fecha_sin_fecha_deja_el_texto_igual():
    assert separar_fecha("comprar detergente", HOY) == (None, "comprar detergente")


def test_buscar_fecha_devuelve_el_tramo_del_texto():
    encontrada = buscar_fecha("lavar los platos manana", HOY)

    assert encontrada is not None
    assert encontrada.fecha == date(2026, 12, 9)
    assert "lavar los platos manana"[encontrada.inicio : encontrada.fin] == "manana"
