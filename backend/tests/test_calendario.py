"""Tests de los nombres de días y meses compartidos por la web y la voz."""

from app.calendario import dia_de_semana, mes_de


def test_dia_de_semana_acepta_nombre_completo_y_corto():
    assert dia_de_semana("miercoles") == 2
    assert dia_de_semana("miércoles") == 2
    assert dia_de_semana("mie") == 2
    assert dia_de_semana("Domingo") == 6


def test_dia_de_semana_devuelve_none_si_no_es_un_dia():
    assert dia_de_semana("diciembre") is None


def test_mes_de_acepta_nombre_completo_y_corto():
    assert mes_de("diciembre") == 12
    assert mes_de("DIC") == 12
    assert mes_de("septiembre") == 9


def test_mes_de_devuelve_none_si_no_es_un_mes():
    assert mes_de("viernes") is None
