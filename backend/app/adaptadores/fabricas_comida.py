"""Fábrica compartida de comidas para los adaptadores HTTP y web.

Los dos adaptadores reciben los mismos datos del usuario y deben construir la
misma comida concreta. Las clases y sus datos extra viven en el catálogo del
dominio, compartido con la persistencia.
"""

from __future__ import annotations

from datetime import date

from app.domain.comidas import Comida, TipoComida, Unidad
from app.domain.comidas.catalogo import CAMPO_EXTRA_POR_TIPO, CLASES_POR_TIPO


def fabricar_comida(
    tipo: TipoComida,
    *,
    nombre: str,
    cantidad: int,
    unidad: Unidad = Unidad.UNIDADES,
    fecha_vencimiento: date | None = None,
    origen: str | None = None,
    temporada: str | None = None,
) -> Comida:
    """Crea la comida del tipo elegido con sus datos extra correspondientes."""
    datos: dict[str, object] = {
        "nombre": nombre,
        "cantidad": cantidad,
        "unidad": unidad,
        "fecha_vencimiento": fecha_vencimiento,
    }
    extras = {"origen": origen, "temporada": temporada}
    campo = CAMPO_EXTRA_POR_TIPO.get(tipo)
    if campo is not None:
        datos[campo] = extras[campo]
    return CLASES_POR_TIPO[tipo].crear(**datos)
