"""Tests de los helpers de fechas compartidos por todas las capas."""

from datetime import UTC, date, datetime

import pytest

from app.domain.comidas.carne import Carne
from app.domain.fechas import ZONA_HORARIA, fecha_o_hoy, hoy, parsear_fecha_iso


def _fijar_instante(monkeypatch, instante: datetime) -> None:
    """Fija el reloj de los tests, sin depender del reloj real."""
    monkeypatch.setattr("app.domain.fechas._ahora", lambda: instante)


def test_hoy_usa_la_zona_horaria_de_argentina():
    assert ZONA_HORARIA.key == "America/Argentina/Buenos_Aires"


def test_a_las_00_30_utc_en_argentina_todavia_es_el_dia_anterior(monkeypatch):
    _fijar_instante(monkeypatch, datetime(2026, 12, 27, 0, 30, tzinfo=UTC))

    assert hoy() == date(2026, 12, 26)


def test_a_las_03_00_utc_en_argentina_ya_es_el_dia_siguiente(monkeypatch):
    _fijar_instante(monkeypatch, datetime(2026, 12, 27, 3, 0, tzinfo=UTC))

    assert hoy() == date(2026, 12, 27)


def test_una_comida_que_vence_hoy_no_esta_vencida_a_las_21_30(monkeypatch):
    # 21:30 del 26 en Argentina = 00:30 UTC del 27.
    _fijar_instante(monkeypatch, datetime(2026, 12, 27, 0, 30, tzinfo=UTC))
    comida = Carne.crear(nombre="Yogur", cantidad=1, fecha_vencimiento=date(2026, 12, 26))

    assert comida.dias_para_vencer() == 0
    assert comida.esta_vencida() is False


def test_fecha_o_hoy_devuelve_la_recibida():
    fecha = date(2026, 12, 24)

    assert fecha_o_hoy(fecha) is fecha


def test_fecha_o_hoy_usa_hoy_cuando_no_hay_fecha(monkeypatch):
    _fijar_instante(monkeypatch, datetime(2026, 11, 30, 15, 0, tzinfo=UTC))

    assert fecha_o_hoy(None) == date(2026, 11, 30)


def test_parsear_fecha_iso_acepta_texto_vacio_y_fecha_valida():
    assert parsear_fecha_iso("  ", ValueError) is None
    assert parsear_fecha_iso("2026-12-24", ValueError) == date(2026, 12, 24)


def test_parsear_fecha_iso_deja_a_cada_capa_elegir_su_error():
    def fabricar(texto: str) -> RuntimeError:
        return RuntimeError(f"fecha inválida: {texto}")

    with pytest.raises(RuntimeError, match="fecha inválida: 2026-13-01"):
        parsear_fecha_iso("2026-13-01", fabricar)
