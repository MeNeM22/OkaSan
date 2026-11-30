"""Tests de los helpers de fechas compartidos por todas las capas."""

from datetime import date

import pytest

from app.domain.fechas import fecha_o_hoy, parsear_fecha_iso


def test_fecha_o_hoy_devuelve_la_recibida():
    fecha = date(2026, 12, 24)

    assert fecha_o_hoy(fecha) is fecha


def test_fecha_o_hoy_usa_hoy_cuando_no_hay_fecha(monkeypatch):
    hoy = date(2026, 11, 30)

    class FechaFija(date):
        @classmethod
        def today(cls) -> date:
            return hoy

    monkeypatch.setattr("app.domain.fechas.date", FechaFija)

    assert fecha_o_hoy(None) == hoy


def test_parsear_fecha_iso_acepta_texto_vacio_y_fecha_valida():
    assert parsear_fecha_iso("  ", ValueError) is None
    assert parsear_fecha_iso("2026-12-24", ValueError) == date(2026, 12, 24)


def test_parsear_fecha_iso_deja_a_cada_capa_elegir_su_error():
    def fabricar(texto: str) -> RuntimeError:
        return RuntimeError(f"fecha inválida: {texto}")

    with pytest.raises(RuntimeError, match="fecha inválida: 2026-13-01"):
        parsear_fecha_iso("2026-13-01", fabricar)
