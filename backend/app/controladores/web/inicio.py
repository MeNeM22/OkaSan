"""Página de inicio y resumen del hogar."""

from __future__ import annotations

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.adaptadores.identidad import PARAMETRO_LINK
from app.controladores.sesion import RUTA_INICIO, servicio_del_hogar
from app.controladores.web.bienvenida import pagina_bienvenida
from app.controladores.web.comun import redirigir, render
from app.domain.comidas.conservacion import MedioConservacion

router = APIRouter()


@router.get("", response_class=HTMLResponse)
def inicio(request: Request) -> HTMLResponse:
    return pagina_inicio(request)


def registrar_raiz(app: FastAPI) -> None:
    """La raíz del sitio muestra la misma página que /web."""

    @app.get("/", response_class=HTMLResponse, include_in_schema=True)
    def inicio_raiz(request: Request) -> HTMLResponse:
        return pagina_inicio(request)


def pagina_inicio(request: Request) -> HTMLResponse | RedirectResponse:
    # El token del link ya quedó en la cookie: sacarlo de la URL evita que
    # quede en el historial o se filtre por Referer.
    if PARAMETRO_LINK in request.query_params:
        return redirigir(RUTA_INICIO)

    if not getattr(request.state, "hogar_identificado", True):
        return pagina_bienvenida(request)

    servicio = servicio_del_hogar(request)
    estado = servicio.get_estado()
    conteo = {
        "heladera": estado.total_comidas(MedioConservacion.REFRIGERADA),
        "freezer": estado.total_comidas(MedioConservacion.CONGELADA),
        "pendientes": len(servicio.get_tareas_pendientes()),
        "vencidas": len(servicio.get_tareas_vencidas()),
    }
    return render(
        request,
        "inicio.html",
        {"titulo": "Inicio", "seccion": "inicio", "conteo": conteo},
    )
