"""Rutas de salud y estado general de la API."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from app.controladores.api.presentacion import estado_a_respuesta
from app.controladores.sesion import servicio_del_hogar

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    """Chequeo simple: si responde, la aplicación está levantada."""
    return {"status": "ok"}


@router.get("/estado")
def get_estado(request: Request) -> dict[str, Any]:
    return estado_a_respuesta(servicio_del_hogar(request).get_estado())
