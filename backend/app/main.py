"""Punto de entrada del servidor HTTP.

Para levantarlo: `uv run uvicorn app.main:app --reload`.
La variable OKASAN_DATOS permite elegir otro archivo de datos.
"""

import os

from app.adaptadores.http import (
    RUTA_DATOS_POR_DEFECTO,
    VARIABLE_RUTA_DATOS,
    crear_app,
)
from app.infraestructura.repositorio_json import RepositorioJson
from app.servicio_hogar import ServicioHogar

ruta_datos = os.getenv(VARIABLE_RUTA_DATOS, RUTA_DATOS_POR_DEFECTO)
app = crear_app(ServicioHogar(RepositorioJson(ruta_datos)))
