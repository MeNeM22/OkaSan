"""Dominio de comida: la clase, sus tipos y su conservación."""

from app.domain.comidas.carne import Carne
from app.domain.comidas.comida import Comida
from app.domain.comidas.conservacion import MedioConservacion, estimar_vencimiento
from app.domain.comidas.fruta import Fruta
from app.domain.comidas.pescado import Pescado
from app.domain.comidas.tipo_comida import TipoComida
from app.domain.comidas.verdura import Verdura

__all__ = [
    "Carne",
    "Comida",
    "Fruta",
    "MedioConservacion",
    "Pescado",
    "TipoComida",
    "Verdura",
    "estimar_vencimiento",
]
