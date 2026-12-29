"""Páginas y formularios de comidas."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.controladores.sesion import servicio_del_hogar
from app.controladores.web.comun import (
    CODIGO_FORMULARIO_INCORRECTO,
    CODIGO_OK,
    ERRORES_FORMULARIO,
    RUTA_COMIDAS,
    redirigir,
    render,
)
from app.controladores.web.formularios import (
    campo_de_error_comida,
    comida_desde_valores,
    lugar_del_formulario,
    medio_desde_texto,
)
from app.controladores.web.presentacion import (
    ETIQUETAS_COMPARTIMIENTO,
    ETIQUETAS_MEDIO,
    TIPOS_FORMULARIO,
    UNIDADES_FORMULARIO,
    lugares_formulario,
    valores_comida_vacios,
    vista_comida,
)
from app.domain.comidas import Unidad
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.medios import MEDIO_OPUESTO

router = APIRouter()


@router.get("/comidas", response_class=HTMLResponse)
def ver_comidas(
    request: Request, medio: str | None = None, aparato: str | None = None
) -> HTMLResponse:
    return pagina_comidas(request, medio=medio, aparato=aparato)


@router.get("/comidas/nueva", response_class=HTMLResponse)
def formulario_comida(
    request: Request, aparato: str | None = None
) -> HTMLResponse:
    return pagina_comida_nueva(request, aparato=aparato)


@router.post("/comidas/nueva", response_class=HTMLResponse, response_model=None)
def agregar_comida(
    request: Request,
    nombre: Annotated[str, Form()],
    cantidad: Annotated[str, Form()],
    tipo: Annotated[str, Form()],
    lugar: Annotated[str, Form()] = "",
    medio: Annotated[str, Form()] = "",
    unidad: Annotated[str, Form()] = Unidad.UNIDADES.value,
    fecha_vencimiento: Annotated[str, Form()] = "",
    origen: Annotated[str, Form()] = "",
    temporada: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    valores = {
        "nombre": nombre,
        "cantidad": cantidad,
        "unidad": unidad,
        "tipo": tipo,
        "lugar": lugar,
        "medio": medio,
        "fecha_vencimiento": fecha_vencimiento,
        "origen": origen,
        "temporada": temporada,
    }
    servicio = servicio_del_hogar(request)
    try:
        aparato_id, medio_elegido = lugar_del_formulario(servicio.get_estado(), valores)
        servicio.agregar_comida(
            lambda: comida_desde_valores(valores),
            medio=medio_elegido,
            aparato_id=aparato_id,
        )
    except ERRORES_FORMULARIO as error:
        return pagina_comida_nueva(
            request, valores, str(error), CODIGO_FORMULARIO_INCORRECTO
        )
    return redirigir(f"{RUTA_COMIDAS}?aparato={aparato_id}")


@router.post("/comidas/mover", response_class=HTMLResponse, response_model=None)
def mover_comida(
    request: Request,
    nombre: Annotated[str, Form()],
    desde: Annotated[str, Form()],
    hacia: Annotated[str, Form()],
    aparato: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    try:
        medio_desde = medio_desde_texto(desde)
        servicio_del_hogar(request).mover_comida(
            nombre,
            desde=medio_desde,
            hacia=medio_desde_texto(hacia),
            aparato_id=aparato or None,
        )
    except ERRORES_FORMULARIO as error:
        return pagina_comidas(
            request,
            aparato=aparato or None,
            error=str(error),
            codigo=CODIGO_FORMULARIO_INCORRECTO,
        )
    if aparato:
        return redirigir(f"{RUTA_COMIDAS}?aparato={aparato}")
    return redirigir(f"{RUTA_COMIDAS}?medio={medio_desde.value}")


@router.post("/comidas/quitar", response_class=HTMLResponse, response_model=None)
def quitar_comida(
    request: Request,
    nombre: Annotated[str, Form()],
    medio: Annotated[str, Form()],
    aparato: Annotated[str, Form()] = "",
) -> HTMLResponse | RedirectResponse:
    try:
        medio_objetivo = medio_desde_texto(medio)
        servicio_del_hogar(request).quitar_comida(
            nombre, medio=medio_objetivo, aparato_id=aparato or None
        )
    except ERRORES_FORMULARIO as error:
        return pagina_comidas(
            request,
            aparato=aparato or None,
            error=str(error),
            codigo=CODIGO_FORMULARIO_INCORRECTO,
        )
    if aparato:
        return redirigir(f"{RUTA_COMIDAS}?aparato={aparato}")
    return redirigir(f"{RUTA_COMIDAS}?medio={medio_objetivo.value}")


def pagina_comidas(
    request: Request,
    medio: str | None = None,
    aparato: str | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
) -> HTMLResponse:
    medio_activo: MedioConservacion | None = None
    if medio:
        try:
            medio_activo = medio_desde_texto(medio)
        except ValueError as error_de_medio:
            error = error or str(error_de_medio)
            codigo = CODIGO_FORMULARIO_INCORRECTO

    servicio = servicio_del_hogar(request)
    estado = servicio.get_estado()
    aparato_activo = None
    if aparato:
        aparato_activo = estado.get_aparato(aparato)
        if aparato_activo is None:
            error = error or "Esa heladera o freezer ya no existe en el hogar."
            codigo = CODIGO_FORMULARIO_INCORRECTO

    aparatos_visibles = (
        [aparato_activo] if aparato_activo is not None else estado.get_aparatos()
    )
    # Con más de un equipo cada uno lleva su encabezado y adentro sus
    # compartimientos; con uno solo, la página se ve como siempre.
    mostrar_equipo = aparato_activo is None and len(aparatos_visibles) > 1
    grupos = []
    for aparato_visible in aparatos_visibles:
        vistas_del_equipo = []
        for medio_opcion in aparato_visible.get_medios():
            if medio_activo is not None and medio_opcion is not medio_activo:
                continue
            opuesto = MEDIO_OPUESTO[medio_opcion]
            compartimiento = ETIQUETAS_COMPARTIMIENTO[medio_opcion]
            vistas_del_equipo.append(
                {
                    "aparato_id": aparato_visible.get_id(),
                    "aparato_nombre": aparato_visible.get_nombre(),
                    "medio": medio_opcion,
                    "compartimiento": compartimiento,
                    # Si el nombre del equipo ya está arriba, el panel dice solo
                    # el compartimiento: no se repite el mismo título dos veces.
                    "titulo_panel": (
                        compartimiento
                        if mostrar_equipo
                        else aparato_visible.get_nombre()
                    ),
                    "subtitulo_panel": "" if mostrar_equipo else compartimiento,
                    "medio_opuesto": opuesto.value,
                    "destino": (
                        ETIQUETAS_MEDIO[opuesto]
                        if aparato_visible.tiene(opuesto)
                        else None
                    ),
                    "comidas": [
                        vista_comida(comida)
                        for comida in servicio.get_comidas_ordenadas_por_vencimiento(
                            medio_opcion, aparato_id=aparato_visible.get_id()
                        )
                    ],
                }
            )
        grupos.append(
            {
                "id": aparato_visible.get_id(),
                "nombre": aparato_visible.get_nombre(),
                "descripcion": aparato_visible.descripcion(),
                "comidas": sum(len(vista["comidas"]) for vista in vistas_del_equipo),
                "vistas": vistas_del_equipo,
                "separado": mostrar_equipo,
            }
        )
    vistas = [vista for grupo in grupos for vista in grupo["vistas"]]

    if aparato_activo is not None:
        titulo = aparato_activo.get_nombre()
        bajada = aparato_activo.descripcion()
    elif medio_activo is not None:
        titulo = ETIQUETAS_MEDIO[medio_activo]
        bajada = "En todas las heladeras y freezers del hogar."
    else:
        titulo = "Comidas"
        bajada = "Lo que hay en cada heladera o freezer, con lo que se vence primero arriba."

    # Los botones de equipo muestran cuántas comidas tiene cada uno, para
    # saber dónde está lo que se busca antes de entrar.
    conteo_por_equipo = {grupo["id"]: grupo["comidas"] for grupo in grupos}
    equipos = [
        {
            "id": equipo.get_id(),
            "nombre": equipo.get_nombre(),
            "comidas": conteo_por_equipo.get(equipo.get_id(), 0),
            "activo": equipo is aparato_activo,
        }
        for equipo in estado.get_aparatos()
    ]
    return render(
        request,
        "comidas.html",
        {
            "titulo": titulo,
            "bajada": bajada,
            "seccion": "comidas",
            "vistas": vistas,
            "grupos": grupos,
            "equipos": equipos,
            "aparato_activo": (
                aparato_activo.get_id() if aparato_activo is not None else None
            ),
            "total_comidas": sum(len(vista["comidas"]) for vista in vistas),
            "medio_activo": medio_activo.value if medio_activo is not None else None,
            "error": error,
        },
        codigo,
    )


def pagina_comida_nueva(
    request: Request,
    valores: dict[str, str] | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
    aparato: str | None = None,
) -> HTMLResponse:
    estado = servicio_del_hogar(request).get_estado()
    return render(
        request,
        "comida_nueva.html",
        {
            "titulo": "Agregar comida",
            "seccion": "comidas",
            "valores": (
                valores
                if valores is not None
                else valores_comida_vacios(estado, aparato)
            ),
            "tipos": TIPOS_FORMULARIO,
            "lugares": lugares_formulario(estado),
            "unidades": UNIDADES_FORMULARIO,
            "error": error,
            "error_en_formulario": error is not None,
            "campo_error": campo_de_error_comida(error),
        },
        codigo,
    )
