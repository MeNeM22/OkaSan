"""Tablas que asocian cada medio de conservación con su contenedor.

Antes cada capa decidía con un `if refrigerada ... else ...`: un medio nuevo
caía en el freezer sin avisar. Con tablas, el primer lugar que no conozca el
medio falla con `KeyError`.
"""

from __future__ import annotations

from app.domain.comidas.conservacion import MedioConservacion

NOMBRE_CONTENEDOR_POR_MEDIO: dict[MedioConservacion, str] = {
    MedioConservacion.REFRIGERADA: "heladera",
    MedioConservacion.CONGELADA: "freezer",
}

MEDIO_OPUESTO: dict[MedioConservacion, MedioConservacion] = {
    MedioConservacion.REFRIGERADA: MedioConservacion.CONGELADA,
    MedioConservacion.CONGELADA: MedioConservacion.REFRIGERADA,
}
