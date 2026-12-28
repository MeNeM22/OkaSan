"""Traducción de errores de dominio y de guardado a respuestas HTTP."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.adaptadores.errores import ConflictoDeVersionError, ErrorDeDatosGuardados
from app.domain.errores import (
    ComidaEnUsoError,
    ComidaNoEncontradaError,
    ComidasDistintasError,
    DominioError,
    TareaNoEncontradaError,
    TareaYaExisteError,
)

NO_ENCONTRADOS = (ComidaNoEncontradaError, TareaNoEncontradaError)
CONFLICTOS = (ComidaEnUsoError, ComidasDistintasError, TareaYaExisteError)


def codigo_de_error(error: DominioError) -> int:
    if isinstance(error, NO_ENCONTRADOS):
        return 404
    if isinstance(error, CONFLICTOS):
        return 409
    return 400


def registrar_manejo_de_errores(app: FastAPI) -> None:
    """Registra las respuestas JSON que comparten todas las rutas de la API."""

    @app.exception_handler(DominioError)
    async def error_de_dominio(_request: Request, exc: DominioError) -> JSONResponse:
        return JSONResponse(
            status_code=codigo_de_error(exc),
            content={"detalle": str(exc)},
        )

    @app.exception_handler(ConflictoDeVersionError)
    async def conflicto_de_version(
        _request: Request, exc: ConflictoDeVersionError
    ) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detalle": str(exc)})

    @app.exception_handler(ErrorDeDatosGuardados)
    async def error_de_guardado(
        _request: Request, exc: ErrorDeDatosGuardados
    ) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detalle": str(exc)})
