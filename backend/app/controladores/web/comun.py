"""Constantes y utilidades compartidas por las páginas web."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.adaptadores.errores import ConflictoDeVersionError
from app.controladores.sesion import link_del_hogar
from app.domain.errores import DominioError
from app.voz.modelos import LONGITUD_MAXIMA_DE_FRASE

RUTA_PLANTILLAS = Path(__file__).parent / "plantillas"
RUTA_ESTATICA = Path(__file__).parent / "estatico"
PLANTILLAS = Jinja2Templates(directory=RUTA_PLANTILLAS)
# Las plantillas usan el mismo tope que la API para el campo del dictado.
PLANTILLAS.env.globals["longitud_maxima_de_frase"] = LONGITUD_MAXIMA_DE_FRASE


def _version_estaticos() -> str:
    """Fecha del último cambio de los estáticos.

    Va en la URL del CSS y del JS para que el navegador no siga usando los
    archivos viejos después de un despliegue: si el archivo cambia, cambia la
    URL y el navegador lo pide de nuevo.
    """
    cambios = (archivo.stat().st_mtime for archivo in RUTA_ESTATICA.iterdir())
    return str(int(max(cambios, default=0)))


PLANTILLAS.env.globals["version_estaticos"] = _version_estaticos()

RUTA_COMIDAS = "/web/comidas"
RUTA_TAREAS = "/web/tareas"
RUTA_APARATOS = "/web/aparatos"
CANTIDAD_MAXIMA_EQUIPOS_NUEVOS = 4
CODIGO_FORMULARIO_INCORRECTO = 400
CODIGO_REDIRIGIR = 303
CODIGO_OK = 200

ERRORES_FORMULARIO = (DominioError, ValueError, ConflictoDeVersionError)


def redirigir(ruta: str) -> RedirectResponse:
    return RedirectResponse(ruta, status_code=CODIGO_REDIRIGIR)


def es_tablero_ajax(request: Request) -> bool:
    """El tablero pide el mismo POST por fetch y espera JSON, no una redirección."""
    return request.headers.get("x-okasan-tablero") == "1"


def render(
    request: Request,
    plantilla: str,
    contexto: dict[str, Any],
    codigo: int = CODIGO_OK,
) -> HTMLResponse:
    """Renderiza una página agregando el link del hogar a su contexto."""
    return PLANTILLAS.TemplateResponse(
        request,
        plantilla,
        {"link_hogar": link_del_hogar(request), **contexto},
        status_code=codigo,
    )
