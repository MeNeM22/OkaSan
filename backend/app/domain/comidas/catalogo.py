"""Catálogo único de tipos de comida y de sus datos extra.

Lo usan tanto la fábrica de los adaptadores como el mapper de persistencia.
Así un tipo nuevo no puede quedar creado pero no guardado (o al revés).
"""

from __future__ import annotations

from app.domain.comidas.carne import Carne
from app.domain.comidas.comida import Comida
from app.domain.comidas.fruta import Fruta
from app.domain.comidas.lacteo import Lacteo
from app.domain.comidas.pasta import Pasta
from app.domain.comidas.pescado import Pescado
from app.domain.comidas.tipo_comida import TipoComida
from app.domain.comidas.verdura import Verdura

CLASES_POR_TIPO: dict[TipoComida, type[Comida]] = {
    TipoComida.CARNE: Carne,
    TipoComida.PESCADO: Pescado,
    TipoComida.FRUTA: Fruta,
    TipoComida.VERDURA: Verdura,
    TipoComida.PASTA: Pasta,
    TipoComida.LACTEO: Lacteo,
    TipoComida.OTRO: Comida,
}

CAMPO_EXTRA_POR_TIPO: dict[TipoComida, str] = {
    TipoComida.PESCADO: "origen",
    TipoComida.FRUTA: "temporada",
    TipoComida.VERDURA: "temporada",
}
