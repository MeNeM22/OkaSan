"""Rutas de tareas de la API."""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Request

from app.controladores.api.esquemas import (
    EstadoEntrada,
    ResponsableEntrada,
    TareaEntrada,
)
from app.controladores.api.presentacion import tarea_a_respuesta, tareas_a_respuesta
from app.controladores.sesion import servicio_del_hogar
from app.domain.tareas import Persona, Tarea

router = APIRouter()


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


@router.get("/tareas")
def listar_tareas(request: Request) -> list[dict[str, Any]]:
    return tareas_a_respuesta(
        servicio_del_hogar(request).get_tareas_ordenadas_por_vencimiento()
    )


@router.get("/tareas/pendientes")
def tareas_pendientes(request: Request) -> list[dict[str, Any]]:
    return tareas_a_respuesta(servicio_del_hogar(request).get_tareas_pendientes())


@router.get("/tareas/vencidas")
def tareas_vencidas(
    request: Request,
    fecha_actual: date | None = None,
) -> list[dict[str, Any]]:
    return tareas_a_respuesta(
        servicio_del_hogar(request).get_tareas_vencidas(fecha_actual)
    )


@router.get("/tareas/proximas")
def tareas_proximas(
    request: Request,
    fecha_actual: date | None = None,
) -> list[dict[str, Any]]:
    return tareas_a_respuesta(
        servicio_del_hogar(request).get_tareas_proximas(fecha_actual)
    )


@router.post("/tareas", status_code=201)
def agregar_tarea(request: Request, entrada: TareaEntrada) -> dict[str, Any]:
    tarea = _crear_tarea(entrada)
    servicio_del_hogar(request).agregar_tarea(tarea)
    return tarea_a_respuesta(tarea)


@router.patch("/tareas/{nombre}/estado")
def cambiar_estado(
    request: Request,
    nombre: str,
    entrada: EstadoEntrada,
) -> dict[str, Any]:
    tarea = servicio_del_hogar(request).cambiar_estado_tarea(nombre, entrada.estado)
    return tarea_a_respuesta(tarea)


@router.put("/tareas/{nombre}/responsable")
def asignar_responsable(
    request: Request,
    nombre: str,
    entrada: ResponsableEntrada,
) -> dict[str, Any]:
    persona = Persona.crear(nombre=entrada.nombre)
    return tarea_a_respuesta(
        servicio_del_hogar(request).asignar_responsable(nombre, persona)
    )


@router.delete("/tareas/{nombre}/responsable")
def quitar_responsable(request: Request, nombre: str) -> dict[str, Any]:
    return tarea_a_respuesta(servicio_del_hogar(request).quitar_responsable(nombre))


@router.delete("/tareas/{nombre}")
def quitar_tarea(request: Request, nombre: str) -> dict[str, Any]:
    return tarea_a_respuesta(servicio_del_hogar(request).quitar_tarea(nombre))
