"""Validación y texto que comparten los dos repositorios.

JSON y Supabase guardan el mismo documento. Acá viven los chequeos y la
serialización, así los dos repositorios no se desincronizan ni repiten el
mismo mensaje de error.
"""

from __future__ import annotations

import json

from app.adaptadores.mapper import estado_a_datos
from app.domain.errores import ObjetoInvalidoError
from app.domain.estado import Estado
from app.domain.hogar_id import es_id_valido

SANGRIA = 2


def validar_estado(estado: Estado) -> None:
    """Acepta solo un `Estado`: es lo único que se persiste."""
    if not isinstance(estado, Estado):
        raise ObjetoInvalidoError("Solo se puede guardar un Estado")


def validar_hogar(hogar_id: str) -> None:
    """El id guardado siempre es el hash de un token."""
    if not es_id_valido(hogar_id):
        raise ObjetoInvalidoError("El id de hogar no es válido")


def documento_de(estado: Estado, *, legible: bool = False) -> str:
    """El estado como texto JSON; `legible` agrega sangría y salto final."""
    if not legible:
        return json.dumps(estado_a_datos(estado), ensure_ascii=False)
    return json.dumps(estado_a_datos(estado), ensure_ascii=False, indent=SANGRIA) + "\n"
