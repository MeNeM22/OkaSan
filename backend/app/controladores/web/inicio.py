"""Página de inicio y resumen del hogar."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.adaptadores.identidad import PARAMETRO_LINK
from app.controladores.sesion import RUTA_INICIO, servicio_del_hogar
from app.controladores.web.bienvenida import pagina_bienvenida
from app.controladores.web.comun import RUTA_COMIDAS, RUTA_TAREAS, redirigir, render
from app.controladores.web.presentacion import etiqueta_vencimiento
from app.domain.comidas.conservacion import MedioConservacion

router = APIRouter()

# Cuántas cosas por vencer entran en la columna de burbujas del inicio.
TARJETAS = 6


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
    comidas_totales = estado.total_comidas(MedioConservacion.REFRIGERADA) + estado.total_comidas(
        MedioConservacion.CONGELADA
    )
    conteo = {
        "heladera": estado.total_comidas(MedioConservacion.REFRIGERADA),
        "freezer": estado.total_comidas(MedioConservacion.CONGELADA),
        "pendientes": len(servicio.get_tareas_pendientes()),
        "tareas_vencidas": len(servicio.get_tareas_vencidas()),
        "comidas_vencidas": len(servicio.get_comidas_vencidas()),
    }
    return render(
        request,
        "inicio.html",
        {
            "titulo": "Inicio",
            "seccion": "inicio",
            "conteo": conteo,
            "tarjetas": agenda_del_hogar(servicio),
            "hogar_vacio": comidas_totales == 0 and not servicio.get_tareas(),
        },
    )


def agenda_del_hogar(servicio: Any) -> list[dict[str, str]]:
    """Lo que vence primero, sea comida o tarea, para las burbujas del inicio.

    Lo que hay que comer o hacer antes de que se pase. Cada tarjeta lleva a
    donde está: la comida a su heladera o freezer y la tarea al tablero.
    """
    filas: list[dict[str, str]] = []

    for aparato in servicio.get_estado().get_aparatos():
        for medio in aparato.get_medios():
            for comida in servicio.get_comidas_ordenadas_por_vencimiento(
                medio, aparato_id=aparato.get_id()
            ):
                dias = comida.dias_para_vencer()
                if dias is None:
                    continue
                filas.append(
                    _fila(
                        tipo="comida",
                        icono=("🥬" if medio is MedioConservacion.REFRIGERADA else "❄️"),
                        clase=(
                            "heladera"
                            if medio is MedioConservacion.REFRIGERADA
                            else "freezer"
                        ),
                        nombre=comida.get_nombre(),
                        detalle=aparato.get_nombre(),
                        dias=dias,
                        url=(
                            f"{RUTA_COMIDAS}?aparato={aparato.get_id()}"
                            f"#lugar-{aparato.get_id()}-{medio.value}"
                        ),
                    )
                )

    for tarea in servicio.get_tareas_pendientes():
        dias = tarea.dias_para_vencer()
        if dias is None:
            continue
        responsable = tarea.get_responsable()
        filas.append(
            _fila(
                tipo="tarea",
                icono="✦",
                clase="tareas",
                nombre=tarea.get_nombre(),
                detalle=(
                    responsable.get_nombre() if responsable is not None else "Sin responsable"
                ),
                dias=dias,
            )
        )

    filas.sort(key=lambda fila: (int(fila["dias"]), fila["nombre"].lower()))
    return _mas_cercanas(filas)


def _mas_cercanas(filas: list[dict[str, str]]) -> list[dict[str, str]]:
    """Las que están más cerca de vencer, con al menos una comida y una tarea.

    Sin la mezcla, todas las burbujas podían ser tareas y el inicio no
    mostraba ninguna comida, aunque hubiera una por vencer.
    """
    elegidas: list[dict[str, str]] = []
    for tipo in ("comida", "tarea"):
        for fila in filas:
            if fila["tipo"] == tipo:
                elegidas.append(fila)
                break
    for fila in filas:
        if len(elegidas) >= TARJETAS:
            break
        if fila not in elegidas:
            elegidas.append(fila)
    elegidas.sort(key=lambda fila: (int(fila["dias"]), fila["nombre"].lower()))
    return elegidas


def _fila(
    *, tipo: str, icono: str, clase: str, nombre: str, detalle: str, dias: int, url: str = ""
) -> dict[str, str]:
    return {
        "tipo": tipo,
        "url": url or (RUTA_COMIDAS if tipo == "comida" else RUTA_TAREAS),
        "icono": icono,
        "clase": clase,
        "nombre": nombre,
        "detalle": detalle,
        "dias": str(dias),
        "vencimiento_texto": etiqueta_vencimiento(dias)["vencimiento_texto"],
        "vencimiento_clase": etiqueta_vencimiento(dias)["vencimiento_clase"],
    }
