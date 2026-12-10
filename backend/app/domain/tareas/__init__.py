"""Dominio de tareas del hogar: personas, tareas y su lista."""

from app.domain.tareas.lista_tareas import DIAS_PARA_PROXIMAS, ListaDeTareas
from app.domain.tareas.persona import Persona
from app.domain.tareas.tarea import EstadoTarea, Tarea

__all__ = [
    "DIAS_PARA_PROXIMAS",
    "EstadoTarea",
    "ListaDeTareas",
    "Persona",
    "Tarea",
]
