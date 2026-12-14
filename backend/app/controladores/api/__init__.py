"""Registro de las rutas de la API."""

from __future__ import annotations

from fastapi import FastAPI

from app.controladores.api import comidas, salud, tareas, voz
from app.controladores.api.errores import registrar_manejo_de_errores


def registrar_api(app: FastAPI) -> None:
    registrar_manejo_de_errores(app)
    for router in (salud.router, comidas.router, tareas.router, voz.router):
        app.include_router(router)
