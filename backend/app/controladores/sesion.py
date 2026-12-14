"""Elección del hogar que corresponde a cada request.

El link manda; si no hay link se usa la cookie. Cuando no hay ninguna de las
dos, una página web muestra la bienvenida y espera a que la persona cree un
hogar o se una con un código. La cookie se fija en la respuesta para que los
siguientes clics no tengan que arrastrar el token por la URL.
"""

from __future__ import annotations

from fastapi import HTTPException, Request
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.adaptadores.identidad import (
    PARAMETRO_LINK,
    es_token_valido,
    generar_token,
    hash_token,
)
from app.sistemas import SistemaHogar

NOMBRE_COOKIE = "okasan_hogar"
RUTA_INICIO = "/web"
DURACION_COOKIE = 60 * 60 * 24 * 365  # un año
RUTAS_SIN_HOGAR = ("/health", "/docs", "/openapi.json", "/redoc")
RUTAS_WEB_PUBLICAS = ("/", RUTA_INICIO, f"{RUTA_INICIO}/nuevo", f"{RUTA_INICIO}/unirse")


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

    token = request.query_params.get(PARAMETRO_LINK)
    token_de_cookie = request.cookies.get(NOMBRE_COOKIE)
    identificado = False
    if token is not None:
        if not es_token_valido(token):
            raise HTTPException(
                status_code=400,
                detail="Este link de hogar no es válido. Pedí uno nuevo.",
            )
        if token != token_de_cookie:
            request.state.token_para_cookie = token
        identificado = True
    elif token_de_cookie is not None and es_token_valido(token_de_cookie):
        token = token_de_cookie
        identificado = True
    else:
        token = generar_token()
        # La API mantiene el comportamiento de antes: el primer llamado crea su
        # propia identidad. La web espera a que la persona elija en la bienvenida.
        if not _es_ruta_web(ruta):
            request.state.token_para_cookie = token

    request.state.token_hogar = token
    request.state.hogar_identificado = identificado

    if not identificado and _es_ruta_web(ruta):
        if ruta not in RUTAS_WEB_PUBLICAS:
            raise FaltaHogarError()
        # La bienvenida, crear y unirse no necesitan cargar un estado.
        return

    request.state.servicio = SistemaHogar(
        aplicacion.state.repositorio, hash_token(token)
    )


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
                token: str | None = scope.setdefault("state", {}).get(
                    "token_para_cookie"
                )
                if token is not None:
                    cabeceras = MutableHeaders(scope=mensaje)
                    cabeceras.append("set-cookie", _valor_cookie(scope, token))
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


def _es_https(scope: Scope) -> bool:
    """Detrás de Render el esquema viene en `X-Forwarded-Proto`."""
    cabeceras = Headers(scope=scope)
    protocolo = cabeceras.get("x-forwarded-proto", scope.get("scheme", "http"))
    return protocolo.split(",")[0].strip() == "https"
