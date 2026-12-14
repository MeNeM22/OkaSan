"""Controladores web: renderizan plantillas y llaman al servicio de aplicación.

La web no conoce SQL ni el repositorio: solo usa `SistemaHogar`, igual que la
API. Las plantillas se arman en el servidor, así el navegador recibe HTML listo;
el JavaScript es solo decoración y comodidad: muestra u oculta campos según el
tipo de comida, anima contadores y deja arrastrar las tareas entre columnas
usando el mismo endpoint POST de siempre, por fetch y sin recargar la página.
Si el JS no está, el formulario sigue haciendo el POST de toda la vida.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, FastAPI, Form, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.adaptadores.identidad import (
    PARAMETRO_LINK,
    generar_token,
    hash_token,
    token_desde_entrada,
)
from app.controladores.sesion import (
    RUTA_INICIO,
    FaltaHogarError,
    link_del_hogar,
    servicio_del_hogar,
)
from app.domain.aparato import LONGITUD_MAXIMA_NOMBRE, Aparato
from app.domain.comidas import Comida, TipoComida, Unidad
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.fabrica import fabricar_comida
from app.domain.errores import DominioError
from app.domain.fechas import parsear_fecha_iso
from app.domain.medios import MEDIO_OPUESTO
from app.domain.tareas import DIAS_PARA_PROXIMAS, EstadoTarea, Persona, Tarea
from app.estado import Estado
from app.infraestructura.mapper import comida_a_datos, tarea_a_datos
from app.sistemas import SistemaHogar
from app.voz.modelos import LONGITUD_MAXIMA_DE_FRASE
from app.web.fechas_texto import fecha_limite_legible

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

ERRORES_FORMULARIO = (DominioError, ValueError)

ETIQUETAS_TIPO: dict[TipoComida, str] = {
    TipoComida.FRUTA: "Fruta",
    TipoComida.VERDURA: "Verdura",
    TipoComida.CARNE: "Carne",
    TipoComida.PESCADO: "Pescado",
    TipoComida.PASTA: "Pasta",
    TipoComida.LACTEO: "Lácteo",
    TipoComida.OTRO: "Otro",
}
ETIQUETAS_MEDIO: dict[MedioConservacion, str] = {
    MedioConservacion.REFRIGERADA: "Heladera",
    MedioConservacion.CONGELADA: "Freezer",
}
# Cómo se llama cada compartimiento dentro de un equipo.
ETIQUETAS_COMPARTIMIENTO: dict[MedioConservacion, str] = {
    MedioConservacion.REFRIGERADA: "Frío",
    MedioConservacion.CONGELADA: "Freezer",
}
COMPARTIMIENTOS_EQUIPO: list[dict[str, str]] = [
    {"value": "ambos", "label": "Frío y freezer"},
    {"value": "frio", "label": "Solo frío"},
    {"value": "freezer", "label": "Solo freezer"},
]
ETIQUETAS_UNIDAD: dict[Unidad, str] = {
    Unidad.UNIDADES: "Unidades",
    Unidad.GRAMOS: "Gramos",
}
ETIQUETAS_ESTADO: dict[EstadoTarea, str] = {
    EstadoTarea.PENDIENTE: "Pendiente",
    EstadoTarea.EN_CURSO: "En curso",
    EstadoTarea.HECHA: "Hecha",
}

def _opciones_formulario[E: StrEnum](etiquetas: dict[E, str]) -> list[dict[str, str]]:
    """Opciones {value, label} para los <select> de los formularios."""
    return [
        {"value": valor.value, "label": etiqueta}
        for valor, etiqueta in etiquetas.items()
    ]


TIPOS_FORMULARIO = _opciones_formulario(ETIQUETAS_TIPO)
UNIDADES_FORMULARIO = _opciones_formulario(ETIQUETAS_UNIDAD)
# Cada columna del tablero. El orden es el de la vida de una tarea: se empieza,
# se hace y se termina. `detalle` solo ayuda a entender la columna.
COLUMNAS_TABLERO = [
    {
        "estado": EstadoTarea.PENDIENTE.value,
        "titulo": ETIQUETAS_ESTADO[EstadoTarea.PENDIENTE],
        "detalle": "Por empezar",
    },
    {
        "estado": EstadoTarea.EN_CURSO.value,
        "titulo": ETIQUETAS_ESTADO[EstadoTarea.EN_CURSO],
        "detalle": "Se está haciendo",
    },
    {
        "estado": EstadoTarea.HECHA.value,
        "titulo": ETIQUETAS_ESTADO[EstadoTarea.HECHA],
        "detalle": "Listo",
    },
]

def registrar_web(app: FastAPI) -> None:
    """Agrega las páginas HTML a la misma aplicación que sirve la API."""
    router = APIRouter(prefix="/web", include_in_schema=False)

    @app.get("/", response_class=HTMLResponse, include_in_schema=True)
    def inicio_raiz(request: Request) -> HTMLResponse:
        return _pagina_inicio(request)

    @router.get("", response_class=HTMLResponse)
    def inicio(request: Request) -> HTMLResponse:
        return _pagina_inicio(request)

    @router.get("/nuevo", response_class=HTMLResponse, response_model=None)
    def nuevo_hogar(
        request: Request, equipos: str = ""
    ) -> HTMLResponse | RedirectResponse:
        """Primero pregunta cuántos equipos hay; después pide el nombre de cada uno."""
        if getattr(request.app.state, "servicio_fijo", None) is not None:
            return _redirigir(RUTA_INICIO)
        cantidad = _cantidad_de_equipos(equipos)
        if not equipos.strip():
            return _pagina_hogar_nuevo(request)
        if cantidad is None:
            return _pagina_hogar_nuevo(
                request,
                error="Elegí un número de equipos entre 1 y 4.",
                codigo=CODIGO_FORMULARIO_INCORRECTO,
            )
        return _pagina_hogar_nuevo(request, _bloques_hogar_nuevo(cantidad))

    @router.post("/nuevo", response_class=HTMLResponse, response_model=None)
    async def crear_hogar(request: Request) -> HTMLResponse | RedirectResponse:
        if getattr(request.app.state, "servicio_fijo", None) is not None:
            return _redirigir(RUTA_INICIO)
        datos = await request.form()
        cantidad = _cantidad_de_equipos(str(datos.get("equipos", ""))) or 1
        try:
            estado = Estado(aparatos=_aparatos_del_formulario(datos, cantidad))
        except ERRORES_FORMULARIO as error:
            return _pagina_hogar_nuevo(
                request,
                _bloques_hogar_nuevo(cantidad, datos),
                str(error),
                CODIGO_FORMULARIO_INCORRECTO,
            )
        token = generar_token()
        repositorio = getattr(request.app.state, "repositorio", None)
        if repositorio is not None:
            repositorio.guardar(estado, hash_token(token))
        request.state.token_para_cookie = token
        return _redirigir(RUTA_INICIO)

    @router.post("/unirse", response_class=HTMLResponse, response_model=None)
    def unirse(
        request: Request,
        codigo: Annotated[str, Form()] = "",
    ) -> HTMLResponse | RedirectResponse:
        token = token_desde_entrada(codigo)
        if token is None:
            return _pagina_bienvenida(
                request,
                "No reconozco ese código. Pegá el link completo o los 22 caracteres del código.",
                codigo,
            )
        repositorio = getattr(request.app.state, "repositorio", None)
        if repositorio is not None and not SistemaHogar(
            repositorio, hash_token(token)
        ).existe():
            return _pagina_bienvenida(
                request,
                "No encontramos un hogar con ese código. Revisalo o creá uno nuevo.",
                codigo,
            )
        request.state.token_para_cookie = token
        return _redirigir(RUTA_INICIO)

    @router.get("/comidas", response_class=HTMLResponse)
    def ver_comidas(
        request: Request, medio: str | None = None, aparato: str | None = None
    ) -> HTMLResponse:
        return _pagina_comidas(request, medio=medio, aparato=aparato)

    @router.get("/comidas/nueva", response_class=HTMLResponse)
    def formulario_comida(
        request: Request, aparato: str | None = None
    ) -> HTMLResponse:
        return _pagina_comida_nueva(request, aparato=aparato)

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
            comida, aparato_id, medio_elegido = _comida_del_formulario(
                valores, servicio.get_estado()
            )
            servicio.agregar_comida(
                comida, medio=medio_elegido, aparato_id=aparato_id
            )
        except ERRORES_FORMULARIO as error:
            return _pagina_comida_nueva(
                request, valores, str(error), CODIGO_FORMULARIO_INCORRECTO
            )
        return _redirigir(f"{RUTA_COMIDAS}?aparato={aparato_id}")

    @router.post("/comidas/mover", response_class=HTMLResponse, response_model=None)
    def mover_comida(
        request: Request,
        nombre: Annotated[str, Form()],
        desde: Annotated[str, Form()],
        hacia: Annotated[str, Form()],
        aparato: Annotated[str, Form()] = "",
    ) -> HTMLResponse | RedirectResponse:
        try:
            medio_desde = _medio_desde_texto(desde)
            servicio_del_hogar(request).mover_comida(
                nombre,
                desde=medio_desde,
                hacia=_medio_desde_texto(hacia),
                aparato_id=aparato or None,
            )
        except ERRORES_FORMULARIO as error:
            return _pagina_comidas(
                request,
                aparato=aparato or None,
                error=str(error),
                codigo=CODIGO_FORMULARIO_INCORRECTO,
            )
        if aparato:
            return _redirigir(f"{RUTA_COMIDAS}?aparato={aparato}")
        return _redirigir(f"{RUTA_COMIDAS}?medio={medio_desde.value}")

    @router.post("/comidas/quitar", response_class=HTMLResponse, response_model=None)
    def quitar_comida(
        request: Request,
        nombre: Annotated[str, Form()],
        medio: Annotated[str, Form()],
        aparato: Annotated[str, Form()] = "",
    ) -> HTMLResponse | RedirectResponse:
        try:
            medio_objetivo = _medio_desde_texto(medio)
            servicio_del_hogar(request).quitar_comida(
                nombre, medio=medio_objetivo, aparato_id=aparato or None
            )
        except ERRORES_FORMULARIO as error:
            return _pagina_comidas(
                request,
                aparato=aparato or None,
                error=str(error),
                codigo=CODIGO_FORMULARIO_INCORRECTO,
            )
        if aparato:
            return _redirigir(f"{RUTA_COMIDAS}?aparato={aparato}")
        return _redirigir(f"{RUTA_COMIDAS}?medio={medio_objetivo.value}")

    @router.get("/aparatos", response_class=HTMLResponse)
    def ver_aparatos(request: Request) -> HTMLResponse:
        return _pagina_aparatos(request)

    @router.post("/aparatos/nueva", response_class=HTMLResponse, response_model=None)
    def agregar_aparato(
        request: Request,
        nombre: Annotated[str, Form()] = "",
        compartimiento: Annotated[str, Form()] = "ambos",
    ) -> HTMLResponse | RedirectResponse:
        valores = {"nombre": nombre, "compartimiento": compartimiento}
        try:
            frio, freezer = _compartimientos_desde_texto(compartimiento)
            servicio_del_hogar(request).agregar_aparato(
                Aparato.crear(nombre, frio=frio, freezer=freezer)
            )
        except ERRORES_FORMULARIO as error:
            return _pagina_aparatos(
                request, valores, str(error), CODIGO_FORMULARIO_INCORRECTO
            )
        return _redirigir(RUTA_APARATOS)

    @router.post("/aparatos/renombrar", response_class=HTMLResponse, response_model=None)
    def renombrar_aparato(
        request: Request,
        aparato: Annotated[str, Form()],
        nombre: Annotated[str, Form()] = "",
    ) -> HTMLResponse | RedirectResponse:
        try:
            servicio_del_hogar(request).renombrar_aparato(aparato, nombre)
        except ERRORES_FORMULARIO as error:
            return _pagina_aparatos(
                request, error=str(error), codigo=CODIGO_FORMULARIO_INCORRECTO
            )
        return _redirigir(RUTA_APARATOS)

    @router.post("/aparatos/quitar", response_class=HTMLResponse, response_model=None)
    def quitar_aparato(
        request: Request,
        aparato: Annotated[str, Form()],
    ) -> HTMLResponse | RedirectResponse:
        try:
            servicio_del_hogar(request).quitar_aparato(aparato)
        except ERRORES_FORMULARIO as error:
            return _pagina_aparatos(
                request, error=str(error), codigo=CODIGO_FORMULARIO_INCORRECTO
            )
        return _redirigir(RUTA_APARATOS)

    @router.get("/tareas", response_class=HTMLResponse)
    def ver_tareas(request: Request) -> HTMLResponse:
        return _pagina_tareas(request)

    @router.get("/tareas/nueva", response_class=HTMLResponse)
    def formulario_tarea(request: Request) -> HTMLResponse:
        return _pagina_tarea_nueva(request)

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
                responsable=_persona_desde_texto(responsable),
                fecha_limite=_fecha_desde_texto(fecha_limite),
            )
            servicio_del_hogar(request).agregar_tarea(tarea)
        except ERRORES_FORMULARIO as error:
            return _pagina_tarea_nueva(
                request, valores, str(error), CODIGO_FORMULARIO_INCORRECTO
            )
        return _redirigir(RUTA_TAREAS)

    @router.post("/tareas/estado", response_class=HTMLResponse, response_model=None)
    def cambiar_estado(
        request: Request,
        nombre: Annotated[str, Form()],
        estado: Annotated[str, Form()],
    ) -> HTMLResponse | RedirectResponse | JSONResponse:
        try:
            estado_tarea = _estado_desde_texto(estado)
            servicio_del_hogar(request).cambiar_estado_tarea(nombre, estado_tarea)
        except ERRORES_FORMULARIO as error:
            if _es_tablero_ajax(request):
                return JSONResponse(
                    {"detalle": str(error)}, status_code=CODIGO_FORMULARIO_INCORRECTO
                )
            return _pagina_tareas(request, str(error), CODIGO_FORMULARIO_INCORRECTO)
        if _es_tablero_ajax(request):
            return JSONResponse({"nombre": nombre, "estado": estado_tarea.value})
        return _redirigir(RUTA_TAREAS)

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
            return _pagina_tareas(request, str(error), CODIGO_FORMULARIO_INCORRECTO)
        return _redirigir(RUTA_TAREAS)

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
                responsable=_persona_desde_texto(responsable),
                fecha_limite=_fecha_desde_texto(fecha_limite),
            )
        except ERRORES_FORMULARIO as error:
            return _pagina_tareas(request, str(error), CODIGO_FORMULARIO_INCORRECTO)
        return _redirigir(RUTA_TAREAS)

    @router.post("/tareas/quitar", response_class=HTMLResponse, response_model=None)
    def quitar_tarea(
        request: Request,
        nombre: Annotated[str, Form()],
    ) -> HTMLResponse | RedirectResponse:
        try:
            servicio_del_hogar(request).quitar_tarea(nombre)
        except ERRORES_FORMULARIO as error:
            return _pagina_tareas(request, str(error), CODIGO_FORMULARIO_INCORRECTO)
        return _redirigir(RUTA_TAREAS)

    @app.exception_handler(FaltaHogarError)
    async def volver_a_la_bienvenida(
        _request: Request, _exc: FaltaHogarError
    ) -> RedirectResponse:
        return _redirigir(RUTA_INICIO)

    @app.exception_handler(HTTPException)
    async def error_de_link(request: Request, exc: HTTPException) -> Response:
        es_pagina = request.url.path == "/" or request.url.path.startswith("/web")
        if exc.status_code == 400 and es_pagina:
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
                status_code=400,
            )
        return await http_exception_handler(request, exc)

    app.include_router(router)
    app.mount("/web/estatico", StaticFiles(directory=RUTA_ESTATICA), name="web-estatico")


def _redirigir(ruta: str) -> RedirectResponse:
    return RedirectResponse(ruta, status_code=CODIGO_REDIRIGIR)


def _es_tablero_ajax(request: Request) -> bool:
    """El tablero pide el mismo POST por fetch y espera JSON, no una redirección."""
    return request.headers.get("x-okasan-tablero") == "1"


def _render(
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


def _pagina_inicio(request: Request) -> HTMLResponse | RedirectResponse:
    # El token del link ya quedó en la cookie: sacarlo de la URL evita que
    # quede en el historial o se filtre por Referer.
    if PARAMETRO_LINK in request.query_params:
        return _redirigir(RUTA_INICIO)

    if not getattr(request.state, "hogar_identificado", True):
        return _pagina_bienvenida(request)

    servicio = servicio_del_hogar(request)
    estado = servicio.get_estado()
    conteo = {
        "heladera": estado.total_comidas(MedioConservacion.REFRIGERADA),
        "freezer": estado.total_comidas(MedioConservacion.CONGELADA),
        "pendientes": len(servicio.get_tareas_pendientes()),
        "vencidas": len(servicio.get_tareas_vencidas()),
    }
    return _render(
        request,
        "inicio.html",
        {"titulo": "Inicio", "seccion": "inicio", "conteo": conteo},
    )


def _pagina_bienvenida(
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


def _pagina_comidas(
    request: Request,
    medio: str | None = None,
    aparato: str | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
) -> HTMLResponse:
    medio_activo: MedioConservacion | None = None
    if medio:
        try:
            medio_activo = _medio_desde_texto(medio)
        except ValueError as error_de_medio:
            error = error or str(error_de_medio)
            codigo = CODIGO_FORMULARIO_INCORRECTO

    servicio = servicio_del_hogar(request)
    estado = servicio.get_estado()
    aparato_activo = None
    if aparato:
        aparato_activo = estado.get_aparato(aparato)
        if aparato_activo is None:
            error = error or "Ese equipo ya no existe en el hogar."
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
                        _vista_comida(comida)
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
        bajada = "En todos los equipos del hogar."
    else:
        titulo = "Comidas"
        bajada = "Lo que hay en cada equipo, con lo que se vence primero arriba."

    equipos = [
        {
            "id": equipo.get_id(),
            "nombre": equipo.get_nombre(),
            "activo": equipo is aparato_activo,
        }
        for equipo in estado.get_aparatos()
    ]
    return _render(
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


def _pagina_comida_nueva(
    request: Request,
    valores: dict[str, str] | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
    aparato: str | None = None,
) -> HTMLResponse:
    estado = servicio_del_hogar(request).get_estado()
    return _render(
        request,
        "comida_nueva.html",
        {
            "titulo": "Agregar comida",
            "seccion": "comidas",
            "valores": (
                valores
                if valores is not None
                else _valores_comida_vacios(estado, aparato)
            ),
            "tipos": TIPOS_FORMULARIO,
            "lugares": _lugares_formulario(estado),
            "unidades": UNIDADES_FORMULARIO,
            "error": error,
        },
        codigo,
    )


def _pagina_hogar_nuevo(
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


def _pagina_aparatos(
    request: Request,
    valores: dict[str, str] | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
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
    return _render(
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
            "error": error,
        },
        codigo,
    )


def _pagina_tareas(
    request: Request,
    error: str | None = None,
    codigo: int = CODIGO_OK,
) -> HTMLResponse:
    tareas = [
        _vista_tarea(tarea)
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
    return _render(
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


def _pagina_tarea_nueva(
    request: Request,
    valores: dict[str, str] | None = None,
    error: str | None = None,
    codigo: int = CODIGO_OK,
) -> HTMLResponse:
    return _render(
        request,
        "tarea_nueva.html",
        {
            "titulo": "Agregar tarea",
            "seccion": "tareas",
            "valores": valores if valores is not None else _valores_tarea_vacios(),
            "error": error,
        },
        codigo,
    )


def _etiqueta_vencimiento(dias: int | None) -> dict[str, str]:
    """Texto y clase de la etiqueta que se muestra junto a la fecha."""
    if dias is None:
        return {"vencimiento_texto": "sin fecha", "vencimiento_clase": ""}
    if dias < 0:
        return {"vencimiento_texto": "Vencida", "vencimiento_clase": "etiqueta--vencida"}
    if dias == 0:
        return {"vencimiento_texto": "Vence hoy", "vencimiento_clase": "etiqueta--hoy"}
    if dias == 1:
        return {"vencimiento_texto": "Vence en 1 día", "vencimiento_clase": "etiqueta--proxima"}
    return {
        "vencimiento_texto": f"Vence en {dias} días",
        "vencimiento_clase": "etiqueta--proxima",
    }


def _vista_comida(comida: Comida) -> dict[str, Any]:
    datos = comida_a_datos(comida)
    datos["tipo_texto"] = ETIQUETAS_TIPO[TipoComida(datos["tipo"])]
    datos["cantidad_texto"] = comida.get_unidad().texto(comida.get_cantidad())
    dias = comida.dias_para_vencer()
    datos.update(_etiqueta_vencimiento(dias))
    # Buscar y filtrar en el navegador: la fila lleva todo lo que se consulta.
    datos["vencida"] = dias is not None and dias < 0
    datos["proxima"] = dias is not None and 0 <= dias <= DIAS_PARA_PROXIMAS
    datos["buscar"] = f"{datos['nombre']} {datos['tipo_texto']}".lower()
    return datos


def _vista_tarea(tarea: Tarea) -> dict[str, Any]:
    datos = tarea_a_datos(tarea)
    dias = tarea.dias_para_vencer()
    datos["estado_texto"] = ETIQUETAS_ESTADO[EstadoTarea(datos["estado"])]
    datos["fecha_texto"] = fecha_limite_legible(tarea.get_fecha_limite())
    datos["fecha_clase"] = _clase_de_fecha(dias, tarea.get_estado())
    datos["vencida"] = tarea.esta_vencida()
    datos["proxima"] = (
        dias is not None
        and 0 <= dias <= DIAS_PARA_PROXIMAS
        and tarea.get_estado() is not EstadoTarea.HECHA
    )
    datos["iniciales"] = _iniciales(tarea.get_responsable())
    return datos


def _iniciales(persona: Persona | None) -> str:
    """Una o dos letras para el avatar: "Ana" → "A", "Ana Paz" → "AP"."""
    if persona is None:
        return ""
    partes = persona.get_nombre().split()
    return "".join(parte[0] for parte in partes[:2]).upper()


def _clase_de_fecha(dias: int | None, estado: EstadoTarea) -> str:
    """Color de la fecha: vencida, hoy o dentro de la semana."""
    if dias is None or estado is EstadoTarea.HECHA:
        return ""
    if dias < 0:
        return "fecha--vencida"
    if dias == 0:
        return "fecha--hoy"
    if dias <= DIAS_PARA_PROXIMAS:
        return "fecha--proxima"
    return ""


def _lugares_formulario(estado: Estado) -> list[dict[str, str]]:
    """Opciones del select «¿Dónde?»: cada compartimiento de cada equipo."""
    return [
        {
            "value": f"{aparato.get_id()}:{medio.value}",
            "label": f"{aparato.get_nombre()} · {ETIQUETAS_COMPARTIMIENTO[medio]}",
        }
        for aparato in estado.get_aparatos()
        for medio in aparato.get_medios()
    ]


def _cantidad_de_equipos(texto: str) -> int | None:
    """Lee cuántos equipos eligió el usuario; None si no es un número válido."""
    if not texto.strip():
        return None
    try:
        cantidad = int(texto)
    except ValueError:
        return None
    if 1 <= cantidad <= CANTIDAD_MAXIMA_EQUIPOS_NUEVOS:
        return cantidad
    return None


def _bloques_hogar_nuevo(
    cantidad: int, datos: Mapping[str, Any] | None = None
) -> list[dict[str, Any]]:
    """Un bloque por equipo, con nombre ya pensado y los dos compartimientos."""
    return [
        {
            "indice": indice,
            "nombre": _texto_del_formulario(datos, f"nombre_{indice}")
            or _nombre_por_defecto(indice),
            "compartimiento": _texto_del_formulario(datos, f"compartimiento_{indice}")
            or "ambos",
        }
        for indice in range(cantidad)
    ]


def _nombre_por_defecto(indice: int) -> str:
    return "Heladera" if indice == 0 else f"Heladera {indice + 1}"


def _texto_del_formulario(datos: Mapping[str, Any] | None, clave: str) -> str:
    if datos is None:
        return ""
    return str(datos.get(clave, "")).strip()


def _aparatos_del_formulario(
    datos: Mapping[str, Any], cantidad: int
) -> list[Aparato]:
    """Arma los equipos del hogar nuevo con lo que eligió el usuario."""
    aparatos = []
    for indice in range(cantidad):
        nombre = _texto_del_formulario(datos, f"nombre_{indice}")
        if not nombre:
            nombre = _nombre_por_defecto(indice)
        frio, freezer = _compartimientos_desde_texto(
            _texto_del_formulario(datos, f"compartimiento_{indice}") or "ambos"
        )
        aparatos.append(Aparato.crear(nombre, frio=frio, freezer=freezer))
    return aparatos


def _compartimientos_desde_texto(texto: str) -> tuple[bool, bool]:
    """Traduce la opción elegida a qué compartimientos tiene el equipo."""
    if texto == "frio":
        return True, False
    if texto == "freezer":
        return False, True
    if texto == "ambos":
        return True, True
    raise ValueError("Elegí si el equipo tiene frío, freezer o los dos")


def _valores_comida_vacios(
    estado: Estado, aparato_id: str | None = None
) -> dict[str, str]:
    """El formulario arranca en el equipo que se pidió, o en el primero."""
    lugares = _lugares_formulario(estado)
    lugar = lugares[0]["value"]
    aparato = estado.get_aparato(aparato_id) if aparato_id else None
    if aparato is not None and aparato.get_medios():
        lugar = f"{aparato.get_id()}:{aparato.get_medios()[0].value}"
    return {
        "nombre": "",
        "cantidad": "1",
        "unidad": Unidad.UNIDADES.value,
        "tipo": TipoComida.OTRO.value,
        "lugar": lugar,
        "medio": "",
        "fecha_vencimiento": "",
        "origen": "",
        "temporada": "",
    }


def _valores_tarea_vacios() -> dict[str, str]:
    return {"nombre": "", "responsable": "", "fecha_limite": ""}


def _comida_del_formulario(
    valores: dict[str, str], estado: Estado
) -> tuple[Comida, str, MedioConservacion]:
    tipo = _tipo_desde_texto(valores["tipo"])
    aparato_id, medio = _lugar_del_formulario(estado, valores)
    try:
        cantidad = int(valores["cantidad"])
    except ValueError as error:
        raise ValueError("La cantidad debe ser un número entero") from error

    comida = fabricar_comida(
        tipo,
        nombre=valores["nombre"],
        cantidad=cantidad,
        unidad=_valor_desde_texto(Unidad, valores["unidad"], "Unidad"),
        fecha_vencimiento=_fecha_desde_texto(valores["fecha_vencimiento"]),
        origen=valores["origen"] or None,
        temporada=valores["temporada"] or None,
    )
    return comida, aparato_id, medio


def _lugar_del_formulario(
    estado: Estado, valores: dict[str, str]
) -> tuple[str, MedioConservacion]:
    """Lee «aparato:medio» del select o, si falta, el medio suelto de antes."""
    lugar = valores.get("lugar", "").strip()
    medio_texto = valores.get("medio", "").strip()
    aparato_id = ""
    if lugar:
        if ":" not in lugar:
            raise ValueError("Elegí dónde va la comida")
        aparato_id, medio_texto = lugar.split(":", 1)
    medio = _medio_desde_texto(medio_texto)

    if not aparato_id:
        for aparato in estado.get_aparatos():
            if aparato.tiene(medio):
                return aparato.get_id(), medio
        raise ValueError(f"Ningún equipo del hogar tiene {ETIQUETAS_MEDIO[medio]}")

    aparato = estado.get_aparato(aparato_id)
    if aparato is None:
        raise ValueError("Ese equipo ya no existe en el hogar")
    if not aparato.tiene(medio):
        raise ValueError(
            f"«{aparato.get_nombre()}» no tiene {ETIQUETAS_MEDIO[medio].lower()}"
        )
    return aparato_id, medio


def _valor_desde_texto[E: StrEnum](enum: type[E], texto: str, etiqueta: str) -> E:
    """Convierte el texto de un formulario al enum, o falla con ValueError."""
    try:
        return enum(texto)
    except ValueError as error:
        raise ValueError(f"{etiqueta} desconocido: {texto}") from error


def _tipo_desde_texto(texto: str) -> TipoComida:
    return _valor_desde_texto(TipoComida, texto, "Tipo de comida")


def _medio_desde_texto(texto: str) -> MedioConservacion:
    return _valor_desde_texto(MedioConservacion, texto, "Medio de conservación")


def _estado_desde_texto(texto: str) -> EstadoTarea:
    return _valor_desde_texto(EstadoTarea, texto, "Estado de tarea")


def _persona_desde_texto(texto: str) -> Persona | None:
    """El responsable escrito en el formulario, o None si está vacío."""
    return Persona.crear(nombre=texto) if texto.strip() else None


def _fecha_desde_texto(texto: str) -> date | None:
    return parsear_fecha_iso(
        texto, lambda _: ValueError("La fecha debe tener el formato AAAA-MM-DD")
    )
