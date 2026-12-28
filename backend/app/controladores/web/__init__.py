"""Registro de las páginas web y sus recursos estáticos."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from app.controladores.sesion import RUTA_INICIO, FaltaHogarError
from app.controladores.web import aparatos, bienvenida, comidas, inicio, tareas
from app.controladores.web.comun import PLANTILLAS, RUTA_ESTATICA, redirigir


def registrar_web(app: FastAPI) -> None:
    """Agrega las páginas HTML a la misma aplicación que sirve la API."""
    for modulo in (inicio, bienvenida, comidas, tareas, aparatos):
        app.include_router(modulo.router, prefix="/web", include_in_schema=False)
    inicio.registrar_raiz(app)

    @app.exception_handler(FaltaHogarError)
    async def volver_a_la_bienvenida(
        _request: Request, _exc: FaltaHogarError
    ) -> Response:
        return redirigir(RUTA_INICIO)

    @app.exception_handler(HTTPException)
    async def error_de_link(request: Request, exc: HTTPException) -> Response:
        es_pagina = request.url.path == "/" or request.url.path.startswith("/web")
        if exc.status_code in (400, 404) and es_pagina:
            return PLANTILLAS.TemplateResponse(
                request,
                "hogar_invalido.html",
                {
                    "titulo": "Link no válido",
                    "seccion": "inicio",
                    "link_hogar": "",
                    "sin_hogar": True,
                    "detalle": str(exc.detail),
                },
                status_code=exc.status_code,
            )
        return await http_exception_handler(request, exc)

    app.mount(
        "/web/estatico",
        StaticFiles(directory=RUTA_ESTATICA),
        name="web-estatico",
    )
