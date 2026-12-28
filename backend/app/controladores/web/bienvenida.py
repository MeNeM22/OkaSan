"""Bienvenida, creación de un hogar y unión con un código."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.adaptadores.identidad import (
    generar_token,
    hash_token,
    token_desde_entrada,
)
from app.controladores.sesion import RUTA_INICIO
from app.controladores.web.comun import (
    CANTIDAD_MAXIMA_EQUIPOS_NUEVOS,
    CODIGO_FORMULARIO_INCORRECTO,
    CODIGO_OK,
    ERRORES_FORMULARIO,
    PLANTILLAS,
    redirigir,
)
from app.controladores.web.formularios import (
    aparatos_del_formulario,
    bloques_hogar_nuevo,
    cantidad_de_equipos,
)
from app.controladores.web.presentacion import COMPARTIMIENTOS_EQUIPO
from app.domain.aparato import LONGITUD_MAXIMA_NOMBRE
from app.domain.estado import Estado
from app.sistemas import SistemaHogar

router = APIRouter()


@router.get("/nuevo", response_class=HTMLResponse, response_model=None)
def nuevo_hogar(
    request: Request, equipos: str = ""
) -> HTMLResponse | RedirectResponse:
    """Primero pregunta cuántos equipos hay; después pide el nombre de cada uno."""
    if getattr(request.app.state, "servicio_fijo", None) is not None:
        return redirigir(RUTA_INICIO)
    cantidad = cantidad_de_equipos(equipos)
    if not equipos.strip():
        return pagina_hogar_nuevo(request)
    if cantidad is None:
        return pagina_hogar_nuevo(
            request,
            error="Elegí un número de equipos entre 1 y 4.",
            codigo=CODIGO_FORMULARIO_INCORRECTO,
        )
    return pagina_hogar_nuevo(request, bloques_hogar_nuevo(cantidad))


@router.post("/nuevo", response_class=HTMLResponse, response_model=None)
async def crear_hogar(request: Request) -> HTMLResponse | RedirectResponse:
    if getattr(request.app.state, "servicio_fijo", None) is not None:
        return redirigir(RUTA_INICIO)
    datos = await request.form()
    cantidad = cantidad_de_equipos(str(datos.get("equipos", ""))) or 1
    try:
        estado = Estado(aparatos=aparatos_del_formulario(datos, cantidad))
    except ERRORES_FORMULARIO as error:
        return pagina_hogar_nuevo(
            request,
            bloques_hogar_nuevo(cantidad, datos),
            str(error),
            CODIGO_FORMULARIO_INCORRECTO,
        )
    token = generar_token()
    repositorio = getattr(request.app.state, "repositorio", None)
    if repositorio is not None:
        repositorio.guardar(estado, hash_token(token), 0)
    request.state.token_para_cookie = token
    return redirigir(RUTA_INICIO)


@router.post("/unirse", response_class=HTMLResponse, response_model=None)
def unirse(
    request: Request,
    codigo: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    token = token_desde_entrada(codigo)
    if token is None:
        return pagina_bienvenida(
            request,
            "No reconozco ese código. Pegá el link completo o los 22 caracteres del código.",
            codigo,
        )
    repositorio = getattr(request.app.state, "repositorio", None)
    if repositorio is not None and not SistemaHogar(
        repositorio, hash_token(token)
    ).existe():
        return pagina_bienvenida(
            request,
            "No encontramos un hogar con ese código. Revisalo o creá uno nuevo.",
            codigo,
        )
    request.state.token_para_cookie = token
    return redirigir(RUTA_INICIO)


def pagina_bienvenida(
    request: Request,
    error: str | None = None,
    codigo_ingresado: str = "",
) -> HTMLResponse:
    return PLANTILLAS.TemplateResponse(
        request,
        "bienvenida.html",
        {
            "titulo": "Bienvenido",
            "seccion": "inicio",
            "link_hogar": "",
            "sin_hogar": True,
            "error": error,
            "codigo": codigo_ingresado,
        },
        status_code=CODIGO_FORMULARIO_INCORRECTO if error else CODIGO_OK,
    )


def pagina_hogar_nuevo(
    request: Request,
    bloques: list[dict[str, Any]] | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
) -> HTMLResponse:
    return PLANTILLAS.TemplateResponse(
        request,
        "hogar_nuevo.html",
        {
            "titulo": "Crear hogar",
            "seccion": "inicio",
            "link_hogar": "",
            "sin_hogar": True,
            "bloques": bloques or [],
            "compartimientos": COMPARTIMIENTOS_EQUIPO,
            "cantidad_maxima": CANTIDAD_MAXIMA_EQUIPOS_NUEVOS,
            "longitud_maxima_nombre": LONGITUD_MAXIMA_NOMBRE,
            "error": error,
        },
        status_code=codigo,
    )
