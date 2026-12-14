"""Datos que llegan por la API HTTP."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from app.domain.comidas import TipoComida, Unidad
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.tareas import EstadoTarea
from app.voz.modelos import LONGITUD_MAXIMA_DE_FRASE


class ComidaEntrada(BaseModel):
    """Datos que llegan por HTTP para crear una comida."""

    nombre: str
    cantidad: int = Field(gt=0)
    unidad: Unidad = Unidad.UNIDADES
    medio: MedioConservacion
    aparato: str | None = None
    fecha_vencimiento: date | None = None
    tipo: TipoComida = TipoComida.OTRO
    origen: str | None = None
    temporada: str | None = None


class MovimientoEntrada(BaseModel):
    """Datos para mover una comida de un contenedor a otro."""

    nombre: str
    desde: MedioConservacion
    hacia: MedioConservacion
    aparato: str | None = None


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


class VozEntrada(BaseModel):
    """Frase dictada o escrita que se quiere interpretar."""

    texto: str = Field(min_length=1, max_length=LONGITUD_MAXIMA_DE_FRASE)
    hoy: date | None = None
