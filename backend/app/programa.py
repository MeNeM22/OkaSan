"""Composición de la aplicación: une sistema, adaptadores y controladores.

Este es el único lugar que decide qué repositorio se usa, cómo se arma la app y
qué dependencias reciben los controladores. El dominio y los sistemas no
conocen FastAPI ni los detalles de persistencia.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI

from app.adaptadores.repositorio_json import (
    RUTA_DATOS_POR_DEFECTO,
    VARIABLE_RUTA_DATOS,
    RepositorioJson,
)
from app.adaptadores.repositorio_supabase import RepositorioSupabase
from app.controladores.api import registrar_api
from app.controladores.sesion import CookieDelHogar, resolver_hogar
from app.controladores.web import registrar_web
from app.domain.puertos import RepositorioEstado
from app.sistemas import SistemaHogar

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


def crear_app(servicio: SistemaHogar) -> FastAPI:
    """Crea la aplicación con un hogar fijo. La usan los tests de las capas."""
    return _crear_app(servicio_fijo=servicio, repositorio=None)


def crear_app_con_hogares(repositorio: RepositorioEstado) -> FastAPI:
    """Crea la aplicación que elige el hogar por link o cookie en cada request."""
    return _crear_app(servicio_fijo=None, repositorio=repositorio)


def _crear_app(
    *,
    servicio_fijo: SistemaHogar | None,
    repositorio: RepositorioEstado | None,
) -> FastAPI:
    app = FastAPI(
        title="OkaSan", version="1", dependencies=[Depends(resolver_hogar)]
    )
    app.state.servicio_fijo = servicio_fijo
    app.state.repositorio = repositorio
    app.add_middleware(CookieDelHogar)
    registrar_api(app)
    registrar_web(app)
    return app
