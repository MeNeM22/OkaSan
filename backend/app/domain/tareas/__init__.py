"""Dominio de tareas del hogar: personas, tareas y su lista."""

from app.domain.tareas.lista_tareas import ListaDeTareas
from app.domain.tareas.persona import Persona
from app.domain.tareas.tarea import EstadoTarea, Tarea

__all__ = [
    "EstadoTarea",
    "ListaDeTareas",
    "Persona",
    "Tarea",
]
