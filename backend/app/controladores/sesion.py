"""Elección del hogar que corresponde a cada request.

El link manda; si no hay link se usa la cookie. La aplicación solo trabaja con
hogares que existen: los hogares se crean únicamente desde /web/nuevo. Si el
hogar pedido no existe, la API responde 404 y la web muestra la página de link
no válido. Si no hay hogar, la API responde 401 y la web muestra la bienvenida.
Una cookie que apunta a un hogar inexistente se borra para no dejar a la
persona atrapada en un error.
"""

from __future__ import annotations

from fastapi import HTTPException, Request
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.adaptadores.identidad import (
    PARAMETRO_LINK,
    es_token_valido,
    hash_token,
)
from app.sistemas import SistemaHogar

NOMBRE_COOKIE = "okasan_hogar"
RUTA_INICIO = "/web"
DURACION_COOKIE = 60 * 60 * 24 * 365  # un año
RUTAS_SIN_HOGAR = ("/health", "/docs", "/openapi.json", "/redoc")
RUTAS_WEB_PUBLICAS = ("/", RUTA_INICIO, f"{RUTA_INICIO}/nuevo", f"{RUTA_INICIO}/unirse")
MENSAJE_SIN_HOGAR = "Falta el hogar. Entrá con el link que te compartieron."
MENSAJE_HOGAR_INEXISTENTE = (
    "No encontramos un hogar con ese link. Revisalo o pedí uno nuevo."
)
MENSAJE_LINK_INVALIDO = "Este link de hogar no es válido. Pedí uno nuevo."


class FaltaHogarError(Exception):
    """La visita web todavía no eligió un hogar: hay que mostrar la bienvenida."""


def _es_ruta_web(ruta: str) -> bool:
    return ruta == "/" or ruta == RUTA_INICIO or ruta.startswith(f"{RUTA_INICIO}/")


def resolver_hogar(request: Request) -> None:
    """Dependencia global: deja en `request.state` el servicio de este hogar."""
    ruta = request.url.path
    if ruta in RUTAS_SIN_HOGAR or ruta.startswith("/web/estatico"):
        return

    aplicacion = request.app
    fijo = getattr(aplicacion.state, "servicio_fijo", None)
    if fijo is not None:
        request.state.servicio = fijo
        request.state.hogar_identificado = True
        return

    es_web = _es_ruta_web(ruta)
    token_link = request.query_params.get(PARAMETRO_LINK)
    token_cookie = request.cookies.get(NOMBRE_COOKIE)
    viene_de_cookie = False

    if token_link is not None:
        if not es_token_valido(token_link):
            raise HTTPException(status_code=400, detail=MENSAJE_LINK_INVALIDO)
        token: str | None = token_link
    elif token_cookie is not None and es_token_valido(token_cookie):
        token = token_cookie
        viene_de_cookie = True
    else:
        token = None
        if token_cookie is not None:
            # La cookie con formato roto no sirve: se borra.
            request.state.borrar_cookie = True

    if token is None:
        _sin_hogar(request, es_web)
        return

    servicio = SistemaHogar(aplicacion.state.repositorio, hash_token(token))
    if not servicio.existe():
        if viene_de_cookie:
            request.state.borrar_cookie = True
            request.state.hogar_identificado = False
            if es_web:
                if ruta not in RUTAS_WEB_PUBLICAS:
                    raise FaltaHogarError()
                return
        raise HTTPException(status_code=404, detail=MENSAJE_HOGAR_INEXISTENTE)

    request.state.token_hogar = token
    request.state.hogar_identificado = True
    if token != token_cookie:
        request.state.token_para_cookie = token
    request.state.servicio = servicio


def _sin_hogar(request: Request, es_web: bool) -> None:
    """Sin token válido: la web muestra la bienvenida y la API responde 401."""
    request.state.hogar_identificado = False
    if es_web:
        if request.url.path not in RUTAS_WEB_PUBLICAS:
            raise FaltaHogarError()
        return
    raise HTTPException(status_code=401, detail=MENSAJE_SIN_HOGAR)


def servicio_del_hogar(request: Request) -> SistemaHogar:
    """El servicio que dejó `resolver_hogar` para este pedido."""
    return request.state.servicio


def link_del_hogar(request: Request) -> str:
    """La URL que se comparte para entrar a este hogar desde otro dispositivo."""
    if not getattr(request.state, "hogar_identificado", False):
        return ""  # todavía no hay hogar: la web muestra la bienvenida
    token = getattr(request.state, "token_hogar", None)
    if not es_token_valido(token):
        return ""  # modo con hogar fijo (tests): no hay link que mostrar
    esquema = "https" if _es_https(request.scope) else "http"
    anfitrion = Headers(scope=request.scope).get("host") or request.url.netloc
    return f"{esquema}://{anfitrion}{RUTA_INICIO}?{PARAMETRO_LINK}={token}"


class CookieDelHogar:
    """Escribe en la respuesta real la cookie que pidió el resolvedor.

    Un `Response` inyectado en una dependencia no se mezcla con la respuesta que
    devuelve el endpoint (por ejemplo un redirect), así que la cookie se agrega
    directamente al mensaje ASGI de inicio de respuesta.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                estado = scope.setdefault("state", {})
                token: str | None = estado.get("token_para_cookie")
                cabeceras = MutableHeaders(scope=mensaje)
                if token is not None:
                    cabeceras.append("set-cookie", _valor_cookie(scope, token))
                elif estado.get("borrar_cookie"):
                    cabeceras.append("set-cookie", _cookie_borrada(scope))
            await send(mensaje)

        await self.app(scope, receive, enviar)


def _valor_cookie(scope: Scope, token: str) -> str:
    respuesta = Response()
    respuesta.set_cookie(
        key=NOMBRE_COOKIE,
        value=token,
        max_age=DURACION_COOKIE,
        httponly=True,
        samesite="lax",
        secure=_es_https(scope),
        path="/",
    )
    return respuesta.headers["set-cookie"]


def _cookie_borrada(scope: Scope) -> str:
    respuesta = Response()
    respuesta.set_cookie(
        key=NOMBRE_COOKIE,
        value="",
        max_age=0,
        httponly=True,
        samesite="lax",
        secure=_es_https(scope),
        path="/",
    )
    return respuesta.headers["set-cookie"]


def _es_https(scope: Scope) -> bool:
    """Detrás de Render el esquema viene en `X-Forwarded-Proto`."""
    cabeceras = Headers(scope=scope)
    protocolo = cabeceras.get("x-forwarded-proto", scope.get("scheme", "http"))
    return protocolo.split(",")[0].strip() == "https"
