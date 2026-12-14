"""Arranque real del servidor: `app.main` debe elegir el hogar por cookie."""

from __future__ import annotations

import importlib
from pathlib import Path

from fastapi.testclient import TestClient


def test_el_servidor_arranca_con_repositorio_y_resuelve_el_hogar(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("OKASAN_PERSISTENCIA", "json")
    monkeypatch.setenv("OKASAN_DATOS", str(tmp_path / "estado.json"))
    import app.main

    importlib.reload(app.main)

    assert app.main.app.state.servicio_fijo is None
    assert app.main.app.state.repositorio is not None
    cliente = TestClient(app.main.app)
    assert cliente.get("/health").json() == {"status": "ok"}
    # Sin cookie no hay hogar: la web muestra la bienvenida, no un error.
    assert cliente.get("/web").status_code == 200
