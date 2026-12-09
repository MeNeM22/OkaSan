"""Configuración de los tests: ninguno llama a servicios externos."""

import pytest


@pytest.fixture(autouse=True)
def sin_clave_de_ia(monkeypatch):
    """Quita la clave real para que los tests no llamen a Groq."""
    monkeypatch.delenv("VOZ_IA_CLAVE", raising=False)
