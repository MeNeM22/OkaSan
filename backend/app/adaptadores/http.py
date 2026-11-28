"""Adaptador HTTP: expone el servicio de aplicación con FastAPI.

Traduce JSON a objetos del dominio y errores de dominio a códigos HTTP. No
contiene reglas de negocio: eso sigue estando en `app/domain`.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.domain.comidas import (
    Carne,
    Comida,
    Fruta,
    Lacteo,
    Pasta,
    Pescado,
    TipoComida,
    Verdura,
)
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.errores import (
    ComidaEnUsoError,
    ComidaNoEncontradaError,
    ComidasDistintasError,
    DominioError,
    TareaNoEncontradaError,
    TareaYaExisteError,
)
from app.domain.tareas import EstadoTarea, Persona, Tarea
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.mapper import comida_a_datos, estado_a_datos, tarea_a_datos
from app.servicio_hogar import ServicioHogar
from app.web.controladores import registrar_web

VARIABLE_RUTA_DATOS = "OKASAN_DATOS"
RUTA_DATOS_POR_DEFECTO = "datos.json"

NO_ENCONTRADOS = (ComidaNoEncontradaError, TareaNoEncontradaError)
CONFLICTOS = (ComidaEnUsoError, ComidasDistintasError, TareaYaExisteError)

FABRICAS_DE_COMIDA: dict[TipoComida, Callable[..., Comida]] = {
    TipoComida.CARNE: Carne.crear,
    TipoComida.PESCADO: Pescado.crear,
    TipoComida.FRUTA: Fruta.crear,
    TipoComida.VERDURA: Verdura.crear,
    TipoComida.PASTA: Pasta.crear,
    TipoComida.LACTEO: Lacteo.crear,
    TipoComida.OTRO: Comida.crear,
}


class ComidaEntrada(BaseModel):
    """Datos que llegan por HTTP para crear una comida."""

    nombre: str
    cantidad: int = Field(gt=0)
    medio: MedioConservacion
    fecha_vencimiento: date | None = None
    tipo: TipoComida = TipoComida.OTRO
    origen: str | None = None
    temporada: str | None = None


class MovimientoEntrada(BaseModel):
    """Datos para mover una comida de un contenedor a otro."""

    nombre: str
    desde: MedioConservacion
    hacia: MedioConservacion


class TareaEntrada(BaseModel):
    """Datos que llegan por HTTP para crear una tarea."""

    nombre: str
    responsable: str | None = None
    fecha_limite: date | None = None
    estado: EstadoTarea = EstadoTarea.PENDIENTE


class EstadoEntrada(BaseModel):
    """Nuevo estado de una tarea."""

    estado: EstadoTarea


class ResponsableEntrada(BaseModel):
    """Nombre de la persona a asignar."""

    nombre: str


def _crear_comida(entrada: ComidaEntrada) -> Comida:
    datos: dict[str, Any] = {
        "nombre": entrada.nombre,
        "cantidad": entrada.cantidad,
        "fecha_vencimiento": entrada.fecha_vencimiento,
    }
    if entrada.tipo is TipoComida.PESCADO:
        datos["origen"] = entrada.origen
    elif entrada.tipo in (TipoComida.FRUTA, TipoComida.VERDURA):
        datos["temporada"] = entrada.temporada
    return FABRICAS_DE_COMIDA[entrada.tipo](**datos)


def _crear_tarea(entrada: TareaEntrada) -> Tarea:
    responsable = (
        Persona.crear(nombre=entrada.responsable)
        if entrada.responsable is not None
        else None
    )
    return Tarea.crear(
        nombre=entrada.nombre,
        estado=entrada.estado,
        responsable=responsable,
        fecha_limite=entrada.fecha_limite,
    )


def _servicio(request: Request) -> ServicioHogar:
    return request.app.state.servicio


def _codigo_de_error(error: DominioError) -> int:
    if isinstance(error, NO_ENCONTRADOS):
        return 404
    if isinstance(error, CONFLICTOS):
        return 409
    return 400


def crear_app(servicio: ServicioHogar) -> FastAPI:
    """Crea la aplicación HTTP usando el servicio que se le pasa."""
    app = FastAPI(title="OkaSan", version="1")
    app.state.servicio = servicio

    @app.exception_handler(DominioError)
    async def error_de_dominio(_request: Request, exc: DominioError) -> JSONResponse:
        return JSONResponse(
            status_code=_codigo_de_error(exc),
            content={"detalle": str(exc)},
        )

    @app.exception_handler(ErrorDeDatosGuardados)
    async def error_de_guardado(_request: Request, exc: ErrorDeDatosGuardados) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detalle": str(exc)})

    @app.get("/health")
    def health() -> dict[str, str]:
        """Chequeo simple: si responde, la aplicación está levantada."""
        return {"status": "ok"}

    @app.get("/estado")
    def get_estado(request: Request) -> dict[str, Any]:
        return estado_a_datos(_servicio(request).get_estado())

    @app.get("/comidas")
    def listar_comidas(request: Request, medio: MedioConservacion) -> list[dict[str, Any]]:
        return [comida_a_datos(comida) for comida in _servicio(request).get_comidas(medio)]

    @app.post("/comidas", status_code=201)
    def agregar_comida(request: Request, entrada: ComidaEntrada) -> dict[str, Any]:
        comida = _crear_comida(entrada)
        _servicio(request).agregar_comida(comida, medio=entrada.medio)
        return comida_a_datos(comida)

    @app.post("/comidas/mover")
    def mover_comida(request: Request, entrada: MovimientoEntrada) -> dict[str, Any]:
        movida = _servicio(request).mover_comida(
            entrada.nombre,
            desde=entrada.desde,
            hacia=entrada.hacia,
        )
        return comida_a_datos(movida)

    @app.delete("/comidas/{nombre}")
    def quitar_comida(
        request: Request,
        nombre: str,
        medio: MedioConservacion,
    ) -> dict[str, Any]:
        return comida_a_datos(_servicio(request).quitar_comida(nombre, medio=medio))

    @app.get("/tareas")
    def listar_tareas(request: Request) -> list[dict[str, Any]]:
        return [tarea_a_datos(tarea) for tarea in _servicio(request).get_tareas()]

    @app.get("/tareas/pendientes")
    def tareas_pendientes(request: Request) -> list[dict[str, Any]]:
        return [tarea_a_datos(tarea) for tarea in _servicio(request).get_tareas_pendientes()]

    @app.get("/tareas/vencidas")
    def tareas_vencidas(
        request: Request,
        fecha_actual: date | None = None,
    ) -> list[dict[str, Any]]:
        return [
            tarea_a_datos(tarea)
            for tarea in _servicio(request).get_tareas_vencidas(fecha_actual)
        ]

    @app.get("/tareas/proximas")
    def tareas_proximas(
        request: Request,
        fecha_actual: date | None = None,
    ) -> list[dict[str, Any]]:
        return [
            tarea_a_datos(tarea)
            for tarea in _servicio(request).get_tareas_proximas(fecha_actual)
        ]

    @app.post("/tareas", status_code=201)
    def agregar_tarea(request: Request, entrada: TareaEntrada) -> dict[str, Any]:
        tarea = _crear_tarea(entrada)
        _servicio(request).agregar_tarea(tarea)
        return tarea_a_datos(tarea)

    @app.patch("/tareas/{nombre}/estado")
    def cambiar_estado(
        request: Request,
        nombre: str,
        entrada: EstadoEntrada,
    ) -> dict[str, Any]:
        tarea = _servicio(request).cambiar_estado_tarea(nombre, entrada.estado)
        return tarea_a_datos(tarea)

    @app.put("/tareas/{nombre}/responsable")
    def asignar_responsable(
        request: Request,
        nombre: str,
        entrada: ResponsableEntrada,
    ) -> dict[str, Any]:
        persona = Persona.crear(nombre=entrada.nombre)
        return tarea_a_datos(_servicio(request).asignar_responsable(nombre, persona))

    @app.delete("/tareas/{nombre}/responsable")
    def quitar_responsable(request: Request, nombre: str) -> dict[str, Any]:
        return tarea_a_datos(_servicio(request).quitar_responsable(nombre))

    @app.delete("/tareas/{nombre}")
    def quitar_tarea(request: Request, nombre: str) -> dict[str, Any]:
        return tarea_a_datos(_servicio(request).quitar_tarea(nombre))

    registrar_web(app)
    return app
