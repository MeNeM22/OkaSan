"""Ayudas compartidas por los tests de las capas HTTP y web."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from app.adaptadores.errores import ErrorDeDatosGuardados
from app.adaptadores.repositorio_json import RepositorioJson
from app.domain.estado import Estado
from app.domain.puertos import RepositorioEstado
from app.programa import crear_app
from app.sistemas import SistemaHogar

HOGAR_TEST = "a" * 64


class RepositorioQueFalla:
    """Repositorio que falla al guardar, para probar la traducción de errores."""

    def cargar(self, hogar_id: str) -> tuple[Estado, int] | None:
        return None

    def guardar(self, estado: Estado, hogar_id: str, version_esperada: int) -> int:
        raise ErrorDeDatosGuardados("no se pudo guardar")


def archivo_de(tmp_path: Path, hogar_id: str = HOGAR_TEST) -> Path:
    return tmp_path / f"{hogar_id}.json"


def repositorio_de(tmp_path: Path) -> RepositorioJson:
    return RepositorioJson(tmp_path)


def cliente_api(repositorio: RepositorioEstado) -> TestClient:
    return TestClient(crear_app(SistemaHogar(repositorio, HOGAR_TEST)))


def cliente_web(repositorio: RepositorioEstado) -> TestClient:
    return TestClient(
        crear_app(SistemaHogar(repositorio, HOGAR_TEST)), follow_redirects=False
    )


# Un solo juego de casos para las pruebas de orden por vencimiento de la API y
# de la web. Antes cada archivo repetía la misma lista de nombres y días.
CASOS_VENCIMIENTO = (("Lejana", 20), ("Vencida", -1), ("Sin fecha", None), ("Próxima", 2))
ORDEN_POR_VENCIMIENTO = ("Vencida", "Próxima", "Lejana", "Sin fecha")
DIAS_POR_VENCIMIENTO = (-1, 2, 20, None)


def fechas_de_vencimiento(hoy: date) -> tuple[tuple[str, date | None], ...]:
    """Los casos de vencimiento ya convertidos a fechas concretas."""
    return tuple(
        (nombre, None if dias is None else hoy + timedelta(days=dias))
        for nombre, dias in CASOS_VENCIMIENTO
    )
