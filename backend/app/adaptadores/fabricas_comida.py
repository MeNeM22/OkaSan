"""Fábrica compartida de comidas para los adaptadores HTTP y web.

Los dos adaptadores reciben los mismos datos del usuario y deben construir la
misma comida concreta. Tener un solo lugar evita que un tipo nuevo quede fuera
de uno de los dos, como pasó con pasta y lácteo.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any

from app.domain.comidas import (
    Carne,
    Comida,
    Fruta,
    Lacteo,
    Pasta,
    Pescado,
    TipoComida,
    Verdura,
)

FABRICAS_DE_COMIDA: dict[TipoComida, Callable[..., Comida]] = {
    TipoComida.CARNE: Carne.crear,
    TipoComida.PESCADO: Pescado.crear,
    TipoComida.FRUTA: Fruta.crear,
    TipoComida.VERDURA: Verdura.crear,
    TipoComida.PASTA: Pasta.crear,
    TipoComida.LACTEO: Lacteo.crear,
    TipoComida.OTRO: Comida.crear,
}


def fabricar_comida(
    tipo: TipoComida,
    *,
    nombre: str,
    cantidad: int,
    fecha_vencimiento: date | None = None,
    origen: str | None = None,
    temporada: str | None = None,
) -> Comida:
    """Crea la comida del tipo elegido con sus datos extra correspondientes."""
    datos: dict[str, Any] = {
        "nombre": nombre,
        "cantidad": cantidad,
        "fecha_vencimiento": fecha_vencimiento,
    }
    if tipo is TipoComida.PESCADO:
        datos["origen"] = origen
    elif tipo in (TipoComida.FRUTA, TipoComida.VERDURA):
        datos["temporada"] = temporada
    return FABRICAS_DE_COMIDA[tipo](**datos)
