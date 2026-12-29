"""Páginas y formularios de equipos (heladeras y freezers)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.controladores.sesion import servicio_del_hogar
from app.controladores.web.comun import (
    CODIGO_FORMULARIO_INCORRECTO,
    CODIGO_OK,
    ERRORES_FORMULARIO,
    RUTA_APARATOS,
    redirigir,
    render,
)
from app.controladores.web.formularios import compartimientos_desde_texto
from app.controladores.web.presentacion import (
    COMPARTIMIENTOS_EQUIPO,
    ETIQUETAS_COMPARTIMIENTO,
)
from app.domain.aparato import LONGITUD_MAXIMA_NOMBRE, Aparato

router = APIRouter()


@router.get("/aparatos", response_class=HTMLResponse)
def ver_aparatos(request: Request, nuevo: str | None = None) -> HTMLResponse:
    # `?nuevo=1` deja la ventana abierta: es el camino sin JavaScript.
    return pagina_aparatos(request, abrir_ventana=nuevo is not None)


@router.post("/aparatos/nueva", response_class=HTMLResponse, response_model=None)
def agregar_aparato(
    request: Request,
    nombre: Annotated[str, Form()] = "",
    compartimiento: Annotated[str, Form()] = "ambos",
) -> HTMLResponse | RedirectResponse:
    valores = {"nombre": nombre, "compartimiento": compartimiento}
    try:
        frio, freezer = compartimientos_desde_texto(compartimiento)
        servicio_del_hogar(request).agregar_aparato(
            Aparato.crear(nombre, frio=frio, freezer=freezer)
        )
    except ERRORES_FORMULARIO as error:
        return pagina_aparatos(
            request, valores, str(error), CODIGO_FORMULARIO_INCORRECTO, abrir_ventana=True
        )
    return redirigir(RUTA_APARATOS)


@router.post("/aparatos/renombrar", response_class=HTMLResponse, response_model=None)
def renombrar_aparato(
    request: Request,
    aparato: Annotated[str, Form()],
    nombre: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    try:
        servicio_del_hogar(request).renombrar_aparato(aparato, nombre)
    except ERRORES_FORMULARIO as error:
        return pagina_aparatos(
            request, error=str(error), codigo=CODIGO_FORMULARIO_INCORRECTO
        )
    return redirigir(RUTA_APARATOS)


@router.post("/aparatos/quitar", response_class=HTMLResponse, response_model=None)
def quitar_aparato(
    request: Request,
    aparato: Annotated[str, Form()],
) -> HTMLResponse | RedirectResponse:
    try:
        servicio_del_hogar(request).quitar_aparato(aparato)
    except ERRORES_FORMULARIO as error:
        return pagina_aparatos(
            request, error=str(error), codigo=CODIGO_FORMULARIO_INCORRECTO
        )
    return redirigir(RUTA_APARATOS)


def pagina_aparatos(
    request: Request,
    valores: dict[str, str] | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
    abrir_ventana: bool = False,
) -> HTMLResponse:
    estado = servicio_del_hogar(request).get_estado()
    cantidad_equipos = len(estado.get_aparatos())
    equipos = [
        {
            "id": aparato.get_id(),
            "nombre": aparato.get_nombre(),
            "descripcion": aparato.descripcion(),
            "comidas": aparato.cantidad_comidas(),
            "compartimientos": [
                {
                    "nombre": ETIQUETAS_COMPARTIMIENTO[medio],
                    "cantidad": len(aparato.get_contenedor(medio).get_comidas()),
                }
                for medio in aparato.get_medios()
            ],
            "puede_quitar": cantidad_equipos > 1 and aparato.esta_vacio(),
        }
        for aparato in estado.get_aparatos()
    ]
    return render(
        request,
        "aparatos.html",
        {
            "titulo": "Heladeras y freezers",
            "seccion": "aparatos",
            "equipos": equipos,
            "valores": valores
            or {
                "nombre": estado.nombre_para_nuevo_aparato(),
                "compartimiento": "ambos",
            },
            "compartimientos": COMPARTIMIENTOS_EQUIPO,
            "longitud_maxima_nombre": LONGITUD_MAXIMA_NOMBRE,
            "abrir_ventana": abrir_ventana,
            "error": error,
            "error_en_ventana": abrir_ventana and error is not None,
        },
        codigo,
    )
