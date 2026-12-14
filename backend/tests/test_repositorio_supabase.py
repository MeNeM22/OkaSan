"""Tests del repositorio Supabase, sin conectar a una base de datos real."""

from __future__ import annotations

import json
from typing import Any, Self

import psycopg
import pytest

from app.domain.comidas import Carne
from app.domain.errores import ObjetoInvalidoError
from app.domain.puertos import RepositorioEstado
from app.estado import Estado
from app.infraestructura import repositorio_supabase as modulo
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.mapper import estado_a_datos
from app.infraestructura.repositorio_json import RepositorioJson
from app.infraestructura.repositorio_supabase import RepositorioSupabase
from tests.ayudas import HOGAR_TEST


class ConexionFalsa:
    """Imita la conexión de psycopg para verificar las consultas."""

    def __init__(self, fila: tuple[Any, ...] | None = None, error: Exception | None = None):
        self._fila = fila
        self._error = error
        self.sentencias: list[tuple[str, tuple[Any, ...]]] = []
        self.opciones: dict[str, Any] = {}

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> ConexionFalsa:
        if self._error is not None:
            raise self._error
        self.sentencias.append((sql, params))
        return self

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._fila


def _conectar(conexion: ConexionFalsa):
    def fabrica(*_args: object, **kwargs: object) -> ConexionFalsa:
        conexion.opciones = kwargs
        return conexion

    return fabrica


def _estado_con_comida() -> Estado:
    estado = Estado()
    estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=2))
    return estado


def test_el_repositorio_supabase_cumple_el_puerto():
    assert isinstance(RepositorioSupabase("postgresql://ejemplo"), RepositorioEstado)


def test_sin_dsn_no_se_puede_crear():
    with pytest.raises(ErrorDeDatosGuardados, match="Falta la cadena"):
        RepositorioSupabase("")


def test_sin_fila_no_hay_estado(monkeypatch):
    monkeypatch.setattr(modulo.psycopg, "connect", _conectar(ConexionFalsa()))

    assert RepositorioSupabase("postgresql://ejemplo").cargar(HOGAR_TEST) is None


def test_carga_el_estado_guardado(monkeypatch):
    datos = estado_a_datos(_estado_con_comida())
    conexion = ConexionFalsa((datos,))
    monkeypatch.setattr(modulo.psycopg, "connect", _conectar(conexion))

    cargado = RepositorioSupabase("postgresql://ejemplo").cargar(HOGAR_TEST)

    assert cargado is not None
    assert cargado.heladera.get_comida_por_nombre("bife").get_cantidad() == 2
    assert "SELECT datos FROM estado WHERE hogar = %s" in conexion.sentencias[0][0]


def test_carga_datos_que_vienen_como_texto(monkeypatch):
    datos = json.dumps(estado_a_datos(_estado_con_comida()), ensure_ascii=False)
    monkeypatch.setattr(modulo.psycopg, "connect", _conectar(ConexionFalsa((datos,))))

    cargado = RepositorioSupabase("postgresql://ejemplo").cargar(HOGAR_TEST)

    assert cargado is not None
    assert cargado.heladera.get_comida_por_nombre("bife") is not None


def test_guarda_el_documento_completo_con_upsert(monkeypatch):
    estado = _estado_con_comida()
    conexion = ConexionFalsa()
    monkeypatch.setattr(modulo.psycopg, "connect", _conectar(conexion))

    RepositorioSupabase("postgresql://ejemplo").guardar(estado, HOGAR_TEST)

    sql, params = conexion.sentencias[0]
    assert "ON CONFLICT (hogar) DO UPDATE" in sql
    assert conexion.opciones["prepare_threshold"] is None
    assert params[0] == HOGAR_TEST
    assert json.loads(params[1]) == estado_a_datos(estado)


def test_rechaza_objetos_que_no_sean_estado():
    with pytest.raises(ObjetoInvalidoError, match="Solo se puede guardar"):
        RepositorioSupabase("postgresql://ejemplo").guardar({"heladera": []}, HOGAR_TEST)


def test_errores_de_la_base_se_tradicen(monkeypatch):
    error = psycopg.OperationalError("sin conexión")
    monkeypatch.setattr(modulo.psycopg, "connect", _conectar(ConexionFalsa(error=error)))
    repositorio = RepositorioSupabase("postgresql://ejemplo")

    with pytest.raises(ErrorDeDatosGuardados, match="No se pudo leer"):
        repositorio.cargar(HOGAR_TEST)
    with pytest.raises(ErrorDeDatosGuardados, match="No se pudo guardar"):
        repositorio.guardar(Estado(), HOGAR_TEST)


def test_main_elige_supabase_cuando_se_pide(monkeypatch):
    from app import main

    monkeypatch.setenv("OKASAN_PERSISTENCIA", "supabase")
    monkeypatch.setenv("DATABASE_URL", "postgresql://ejemplo")

    assert isinstance(main.crear_repositorio(), RepositorioSupabase)


def test_main_usa_json_por_defecto(monkeypatch):
    from app import main

    monkeypatch.delenv("OKASAN_PERSISTENCIA", raising=False)

    assert isinstance(main.crear_repositorio(), RepositorioJson)


def test_main_falla_sin_url_de_supabase(monkeypatch):
    from app import main

    monkeypatch.setenv("OKASAN_PERSISTENCIA", "supabase")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        main.crear_repositorio()
