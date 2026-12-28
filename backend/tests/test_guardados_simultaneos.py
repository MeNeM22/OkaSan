"""Tests de guardados simultáneos, con JSON y con Supabase simulado.

Cada prueba corre dos veces: una con el repositorio JSON real y otra con
`RepositorioSupabase` conectado a una tabla en memoria que aplica las mismas
sentencias SQL que usa Postgres.
"""

from __future__ import annotations

from typing import Any, Self

import pytest
from fastapi.testclient import TestClient

from app.adaptadores import repositorio_supabase as modulo_supabase
from app.adaptadores.errores import MENSAJE_CONFLICTO, ConflictoDeVersionError
from app.adaptadores.repositorio_supabase import RepositorioSupabase
from app.domain.comidas import Carne, Fruta
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.tareas import Tarea
from app.programa import crear_app
from app.sistemas import SistemaHogar
from tests.ayudas import HOGAR_TEST, cliente_api, repositorio_de


class BaseSupabaseFalsa:
    """Una tabla `estado` en memoria para probar el repositorio sin Postgres."""

    def __init__(self) -> None:
        self.filas: dict[str, tuple[Any, int]] = {}

    def conectar(self, *_args: object, **_kwargs: object) -> ConexionConBase:
        return ConexionConBase(self)


class ConexionConBase:
    """Aplica solo las sentencias que emite `RepositorioSupabase`."""

    def __init__(self, base: BaseSupabaseFalsa) -> None:
        self._base = base
        self._fila: tuple[Any, ...] | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> ConexionConBase:
        if "SELECT datos, version FROM estado WHERE hogar = %s" in sql:
            self._fila = self._base.filas.get(params[0])
        elif (
            "INSERT INTO estado (hogar, datos)" in sql
            and "ON CONFLICT (hogar) DO NOTHING" in sql
        ):
            hogar, datos = params
            if hogar in self._base.filas:
                self._fila = None
            else:
                self._base.filas[hogar] = (datos, 1)
                self._fila = (1,)
        elif "UPDATE estado" in sql and "WHERE hogar = %s AND version = %s" in sql:
            datos, hogar, version = params
            actual = self._base.filas.get(hogar)
            if actual is not None and actual[1] == version:
                nueva = version + 1
                self._base.filas[hogar] = (datos, nueva)
                self._fila = (nueva,)
            else:
                self._fila = None
        else:
            raise AssertionError(f"Sentencia no esperada: {sql}")
        return self

    def fetchone(self) -> tuple[Any, ...] | None:
        return self._fila


@pytest.fixture(params=["json", "supabase"])
def repositorio(request, tmp_path, monkeypatch):
    if request.param == "json":
        return repositorio_de(tmp_path)
    base = BaseSupabaseFalsa()
    monkeypatch.setattr(modulo_supabase.psycopg, "connect", base.conectar)
    return RepositorioSupabase("postgresql://ejemplo")


class RepositorioConCarrera:
    """Permite disparar otro guardado justo antes del siguiente guardado."""

    def __init__(self, interno) -> None:
        self.interno = interno
        self.antes_de_guardar = None

    def cargar(self, hogar_id: str):
        return self.interno.cargar(hogar_id)

    def guardar(self, estado, hogar_id: str, version_esperada: int) -> int:
        accion, self.antes_de_guardar = self.antes_de_guardar, None
        if accion is not None:
            accion()
        return self.interno.guardar(estado, hogar_id, version_esperada)


class RepositorioSiempreCompetido:
    """Antes de cada guardado, otro sistema agrega una tarea nueva."""

    def __init__(self, interno) -> None:
        self.interno = interno
        self.competidores = 0

    def cargar(self, hogar_id: str):
        return self.interno.cargar(hogar_id)

    def guardar(self, estado, hogar_id: str, version_esperada: int) -> int:
        self.competidores += 1
        otro = SistemaHogar(self.interno, hogar_id)
        otro.agregar_tarea(Tarea.crear(nombre=f"Otra {self.competidores}"))
        return self.interno.guardar(estado, hogar_id, version_esperada)


def test_dos_sistemas_agregan_una_tarea_y_quedan_las_dos(repositorio):
    primero = SistemaHogar(repositorio, HOGAR_TEST)
    segundo = SistemaHogar(repositorio, HOGAR_TEST)

    primero.agregar_tarea(Tarea.crear(nombre="Barrer"))
    segundo.agregar_tarea(Tarea.crear(nombre="Lavar"))

    guardado, version = repositorio.cargar(HOGAR_TEST)
    assert [tarea.get_nombre() for tarea in guardado.tareas.get_tareas()] == [
        "Barrer",
        "Lavar",
    ]
    assert version == 2


def test_dos_sistemas_agregan_una_comida_y_quedan_las_dos(repositorio):
    primero = SistemaHogar(repositorio, HOGAR_TEST)
    segundo = SistemaHogar(repositorio, HOGAR_TEST)

    primero.agregar_comida(
        lambda: Carne.crear(nombre="Bife", cantidad=2),
        medio=MedioConservacion.REFRIGERADA,
    )
    segundo.agregar_comida(
        lambda: Fruta.crear(nombre="Manzanas", cantidad=3),
        medio=MedioConservacion.REFRIGERADA,
    )

    guardado, version = repositorio.cargar(HOGAR_TEST)
    assert [comida.get_nombre() for comida in guardado.heladera.get_comidas()] == [
        "Bife",
        "Manzanas",
    ]
    assert version == 2


def test_dos_sistemas_suman_la_misma_comida_sin_perder_cantidad(repositorio):
    primero = SistemaHogar(repositorio, HOGAR_TEST)
    segundo = SistemaHogar(repositorio, HOGAR_TEST)

    primero.agregar_comida(
        lambda: Carne.crear(nombre="Bife", cantidad=2),
        medio=MedioConservacion.REFRIGERADA,
    )
    segundo.agregar_comida(
        lambda: Carne.crear(nombre="Bife", cantidad=3),
        medio=MedioConservacion.REFRIGERADA,
    )

    guardado, _ = repositorio.cargar(HOGAR_TEST)
    comidas = guardado.heladera.get_comidas()
    assert len(comidas) == 1
    assert comidas[0].get_cantidad() == 5


def test_si_uno_borra_la_tarea_el_otro_cambio_responde_404_y_no_la_revive(repositorio):
    SistemaHogar(repositorio, HOGAR_TEST).agregar_tarea(Tarea.crear(nombre="Barrer"))
    en_carrera = RepositorioConCarrera(repositorio)
    cliente = cliente_api(en_carrera)
    en_carrera.antes_de_guardar = lambda: SistemaHogar(
        repositorio, HOGAR_TEST
    ).quitar_tarea("Barrer")

    respuesta = cliente.patch("/tareas/Barrer/estado", json={"estado": "hecha"})

    assert respuesta.status_code == 404
    guardado, _ = repositorio.cargar(HOGAR_TEST)
    assert guardado.tareas.get_tareas() == []


def test_tres_conflictos_seguidos_devuelven_error_y_no_pisan_nada(repositorio):
    competido = RepositorioSiempreCompetido(repositorio)
    servicio = SistemaHogar(competido, HOGAR_TEST)

    with pytest.raises(ConflictoDeVersionError, match="Otra persona cambió el hogar"):
        servicio.agregar_tarea(Tarea.crear(nombre="Nuestra"))

    assert competido.competidores == 3
    guardado, version = repositorio.cargar(HOGAR_TEST)
    assert [tarea.get_nombre() for tarea in guardado.tareas.get_tareas()] == [
        "Otra 1",
        "Otra 2",
        "Otra 3",
    ]
    assert version == 3
    assert [tarea.get_nombre() for tarea in servicio.get_tareas()] == [
        "Otra 1",
        "Otra 2",
        "Otra 3",
    ]


def test_la_api_responde_409_cuando_no_puede_guardar_tras_tres_conflictos(repositorio):
    competido = RepositorioSiempreCompetido(repositorio)
    cliente = cliente_api(competido)

    respuesta = cliente.post("/tareas", json={"nombre": "Nuestra"})

    assert respuesta.status_code == 409
    assert respuesta.json()["detalle"] == MENSAJE_CONFLICTO
    assert competido.competidores == 3
    guardado, _ = repositorio.cargar(HOGAR_TEST)
    assert [tarea.get_nombre() for tarea in guardado.tareas.get_tareas()] == [
        "Otra 1",
        "Otra 2",
        "Otra 3",
    ]


def test_la_web_muestra_el_aviso_cuando_no_puede_guardar(repositorio):
    competido = RepositorioSiempreCompetido(repositorio)
    cliente = TestClient(
        crear_app(SistemaHogar(competido, HOGAR_TEST)), follow_redirects=False
    )

    respuesta = cliente.post("/web/tareas/nueva", data={"nombre": "Nuestra"})

    assert respuesta.status_code == 400
    assert MENSAJE_CONFLICTO in respuesta.text
    guardado, _ = repositorio.cargar(HOGAR_TEST)
    assert [tarea.get_nombre() for tarea in guardado.tareas.get_tareas()] == [
        "Otra 1",
        "Otra 2",
        "Otra 3",
    ]


def test_el_tablero_recibe_json_cuando_no_puede_guardar(repositorio):
    SistemaHogar(repositorio, HOGAR_TEST).agregar_tarea(Tarea.crear(nombre="Barrer"))
    competido = RepositorioSiempreCompetido(repositorio)
    cliente = TestClient(
        crear_app(SistemaHogar(competido, HOGAR_TEST)), follow_redirects=False
    )

    respuesta = cliente.post(
        "/web/tareas/estado",
        data={"nombre": "Barrer", "estado": "hecha"},
        headers={"x-okasan-tablero": "1"},
    )

    assert respuesta.status_code == 400
    assert respuesta.headers["content-type"].startswith("application/json")
    assert respuesta.json()["detalle"] == MENSAJE_CONFLICTO
    guardado, _ = repositorio.cargar(HOGAR_TEST)
    assert guardado.tareas.get_tarea_por_nombre("Barrer").get_estado().value == "pendiente"
