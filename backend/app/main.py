"""Punto de entrada del servidor HTTP.

Para levantarlo: `uv run uvicorn app.main:app --reload`.
Por defecto usa el archivo datos.json. Para usar Supabase:

    OKASAN_PERSISTENCIA=supabase DATABASE_URL=... uv run uvicorn app.main:app
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from app.adaptadores.http import (
    RUTA_DATOS_POR_DEFECTO,
    VARIABLE_RUTA_DATOS,
    crear_app,
)
from app.hogares import hash_token
from app.infraestructura.repositorio_json import RepositorioJson
from app.infraestructura.repositorio_supabase import RepositorioSupabase
from app.puertos import RepositorioEstado
from app.servicio_hogar import ServicioHogar

VARIABLE_PERSISTENCIA = "OKASAN_PERSISTENCIA"
VARIABLE_DATABASE_URL = "DATABASE_URL"

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def crear_repositorio() -> RepositorioEstado:
    """Elige dónde se guarda el estado según las variables de entorno."""
    if os.getenv(VARIABLE_PERSISTENCIA, "json").lower() == "supabase":
        dsn = os.getenv(VARIABLE_DATABASE_URL)
        if not dsn:
            raise RuntimeError(
                "Falta DATABASE_URL cuando OKASAN_PERSISTENCIA=supabase"
            )
        return RepositorioSupabase(dsn)
    return RepositorioJson(os.getenv(VARIABLE_RUTA_DATOS, RUTA_DATOS_POR_DEFECTO))


# Hasta el paso 3 hay un único hogar. La resolución por link llega después.
HOGAR_UNICO = hash_token("hogar-unico")

app = crear_app(ServicioHogar(crear_repositorio(), HOGAR_UNICO))
