"""Forma pública de la API, con los días que faltan para vencer."""

from __future__ import annotations

from typing import Any

from app.controladores.presentacion import (
    comida_a_datos,
    estado_a_datos_por_medio,
    propuesta_a_datos,
    tarea_a_datos,
)
from app.domain.comidas import Comida
from app.domain.estado import Estado
from app.domain.tareas import Tarea
from app.voz.modelos import Propuesta


def _con_dias_para_vencer(
    datos: dict[str, Any], objeto: Comida | Tarea
) -> dict[str, Any]:
    """Agrega a los datos los días que faltan para vencer."""
    return {**datos, "dias_para_vencer": objeto.dias_para_vencer()}


def comida_a_respuesta(comida: Comida) -> dict[str, Any]:
    return _con_dias_para_vencer(comida_a_datos(comida), comida)


def tarea_a_respuesta(tarea: Tarea) -> dict[str, Any]:
    return _con_dias_para_vencer(tarea_a_datos(tarea), tarea)


def tareas_a_respuesta(tareas: list[Tarea]) -> list[dict[str, Any]]:
    return [tarea_a_respuesta(tarea) for tarea in tareas]


def estado_a_respuesta(estado: Estado) -> dict[str, Any]:
    return estado_a_datos_por_medio(estado)


def propuesta_a_respuesta(propuesta: Propuesta) -> dict[str, Any]:
    return propuesta_a_datos(propuesta)
