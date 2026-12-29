"""Páginas y formularios de tareas."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from app.controladores.sesion import servicio_del_hogar
from app.controladores.web.comun import (
    CODIGO_FORMULARIO_INCORRECTO,
    CODIGO_OK,
    ERRORES_FORMULARIO,
    RUTA_TAREAS,
    es_tablero_ajax,
    redirigir,
    render,
)
from app.controladores.web.formularios import (
    campo_de_error_tarea,
    estado_desde_texto,
    fecha_desde_texto,
    persona_desde_texto,
)
from app.controladores.web.presentacion import (
    COLUMNAS_TABLERO,
    valores_tarea_vacios,
    vista_tarea,
)
from app.domain.tareas import EstadoTarea, Persona, Tarea

router = APIRouter()


@router.get("/tareas", response_class=HTMLResponse)
def ver_tareas(request: Request) -> HTMLResponse:
    return pagina_tareas(request)


@router.get("/tareas/nueva", response_class=HTMLResponse)
def formulario_tarea(request: Request) -> HTMLResponse:
    return pagina_tarea_nueva(request)


@router.post("/tareas/nueva", response_class=HTMLResponse, response_model=None)
def agregar_tarea(
    request: Request,
    nombre: Annotated[str, Form()],
    responsable: Annotated[str, Form()] = "",
    fecha_limite: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    valores = {
        "nombre": nombre,
        "responsable": responsable,
        "fecha_limite": fecha_limite,
    }
    try:
        tarea = Tarea.crear(
            nombre=nombre,
            responsable=persona_desde_texto(responsable),
            fecha_limite=fecha_desde_texto(fecha_limite),
        )
        servicio_del_hogar(request).agregar_tarea(tarea)
    except ERRORES_FORMULARIO as error:
        return pagina_tarea_nueva(
            request, valores, str(error), CODIGO_FORMULARIO_INCORRECTO
        )
    return redirigir(RUTA_TAREAS)


@router.post("/tareas/estado", response_class=HTMLResponse, response_model=None)
def cambiar_estado(
    request: Request,
    nombre: Annotated[str, Form()],
    estado: Annotated[str, Form()],
) -> HTMLResponse | RedirectResponse | JSONResponse:
    try:
        estado_tarea = estado_desde_texto(estado)
        servicio_del_hogar(request).cambiar_estado_tarea(nombre, estado_tarea)
    except ERRORES_FORMULARIO as error:
        if es_tablero_ajax(request):
            return JSONResponse(
                {"detalle": str(error)}, status_code=CODIGO_FORMULARIO_INCORRECTO
            )
        return pagina_tareas(request, str(error), CODIGO_FORMULARIO_INCORRECTO)
    if es_tablero_ajax(request):
        return JSONResponse({"nombre": nombre, "estado": estado_tarea.value})
    return redirigir(RUTA_TAREAS)


@router.post("/tareas/responsable", response_class=HTMLResponse, response_model=None)
def cambiar_responsable(
    request: Request,
    nombre: Annotated[str, Form()],
    responsable: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    try:
        servicio = servicio_del_hogar(request)
        if responsable.strip():
            servicio.asignar_responsable(nombre, Persona.crear(nombre=responsable))
        else:
            servicio.quitar_responsable(nombre)
    except ERRORES_FORMULARIO as error:
        return pagina_tareas(request, str(error), CODIGO_FORMULARIO_INCORRECTO)
    return redirigir(RUTA_TAREAS)


@router.post("/tareas/editar", response_class=HTMLResponse, response_model=None)
def editar_tarea(
    request: Request,
    nombre: Annotated[str, Form()],
    nuevo_nombre: Annotated[str, Form()],
    responsable: Annotated[str, Form()] = "",
    fecha_limite: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    try:
        servicio_del_hogar(request).editar_tarea(
            nombre,
            nuevo_nombre=nuevo_nombre,
            responsable=persona_desde_texto(responsable),
            fecha_limite=fecha_desde_texto(fecha_limite),
        )
    except ERRORES_FORMULARIO as error:
        return pagina_tareas(request, str(error), CODIGO_FORMULARIO_INCORRECTO)
    return redirigir(RUTA_TAREAS)


@router.post("/tareas/quitar", response_class=HTMLResponse, response_model=None)
def quitar_tarea(
    request: Request,
    nombre: Annotated[str, Form()],
) -> HTMLResponse | RedirectResponse:
    try:
        servicio_del_hogar(request).quitar_tarea(nombre)
    except ERRORES_FORMULARIO as error:
        return pagina_tareas(request, str(error), CODIGO_FORMULARIO_INCORRECTO)
    return redirigir(RUTA_TAREAS)


def pagina_tareas(
    request: Request,
    error: str | None = None,
    codigo: int = CODIGO_OK,
) -> HTMLResponse:
    tareas = [
        vista_tarea(tarea)
        for tarea in servicio_del_hogar(request).get_tareas_ordenadas_por_vencimiento()
    ]
    columnas = [
        {
            **columna,
            "tareas": [tarea for tarea in tareas if tarea["estado"] == columna["estado"]],
        }
        for columna in COLUMNAS_TABLERO
    ]
    total = len(tareas)
    hechas = len([tarea for tarea in tareas if tarea["estado"] == EstadoTarea.HECHA.value])
    return render(
        request,
        "tareas.html",
        {
            "titulo": "Tareas",
            "seccion": "tareas",
            "columnas": columnas,
            "total_tareas": total,
            "hechas": hechas,
            "porcentaje_hecho": round(hechas / total * 100) if total else 0,
            "responsables": sorted(
                {tarea["responsable"] for tarea in tareas if tarea["responsable"]},
                key=str.lower,
            ),
            "error": error,
        },
        codigo,
    )


def pagina_tarea_nueva(
    request: Request,
    valores: dict[str, str] | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
) -> HTMLResponse:
    return render(
        request,
        "tarea_nueva.html",
        {
            "titulo": "Agregar tarea",
            "seccion": "tareas",
            "valores": valores if valores is not None else valores_tarea_vacios(),
            "error": error,
            "error_en_formulario": error is not None,
            "campo_error": campo_de_error_tarea(error),
        },
        codigo,
    )
