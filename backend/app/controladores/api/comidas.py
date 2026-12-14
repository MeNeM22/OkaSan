"""Rutas de comidas de la API."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from app.controladores.api.esquemas import ComidaEntrada, MovimientoEntrada
from app.controladores.api.presentacion import comida_a_respuesta
from app.controladores.sesion import servicio_del_hogar
from app.domain.comidas import Comida
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.fabrica import fabricar_comida

router = APIRouter()


def _crear_comida(entrada: ComidaEntrada) -> Comida:
    return fabricar_comida(
        entrada.tipo,
        nombre=entrada.nombre,
        cantidad=entrada.cantidad,
        unidad=entrada.unidad,
        fecha_vencimiento=entrada.fecha_vencimiento,
        origen=entrada.origen,
        temporada=entrada.temporada,
    )


@router.get("/comidas")
def listar_comidas(
    request: Request, medio: MedioConservacion, aparato: str | None = None
) -> list[dict[str, Any]]:
    comidas = servicio_del_hogar(request).get_comidas_ordenadas_por_vencimiento(
        medio, aparato_id=aparato
    )
    return [comida_a_respuesta(comida) for comida in comidas]


@router.post("/comidas", status_code=201)
def agregar_comida(request: Request, entrada: ComidaEntrada) -> dict[str, Any]:
    comida = _crear_comida(entrada)
    servicio_del_hogar(request).agregar_comida(
        comida, medio=entrada.medio, aparato_id=entrada.aparato
    )
    return comida_a_respuesta(comida)


@router.post("/comidas/mover")
def mover_comida(request: Request, entrada: MovimientoEntrada) -> dict[str, Any]:
    movida = servicio_del_hogar(request).mover_comida(
        entrada.nombre,
        desde=entrada.desde,
        hacia=entrada.hacia,
        aparato_id=entrada.aparato,
    )
    return comida_a_respuesta(movida)


@router.delete("/comidas/{nombre}")
def quitar_comida(
    request: Request,
    nombre: str,
    medio: MedioConservacion,
    aparato: str | None = None,
) -> dict[str, Any]:
    return comida_a_respuesta(
        servicio_del_hogar(request).quitar_comida(
            nombre, medio=medio, aparato_id=aparato
        )
    )
