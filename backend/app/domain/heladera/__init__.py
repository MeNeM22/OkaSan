"""Dominio de la heladera: comida y su conservación."""

from app.domain.heladera.carne import Carne
from app.domain.heladera.comida import Comida
from app.domain.heladera.fruta import Fruta
from app.domain.heladera.heladera import Heladera
from app.domain.heladera.pescado import Pescado
from app.domain.heladera.tipo_comida import TipoComida
from app.domain.heladera.verdura import Verdura

__all__ = [
    "Carne",
    "Comida",
    "Fruta",
    "Heladera",
    "Pescado",
    "TipoComida",
    "Verdura",
]
