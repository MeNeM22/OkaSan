"""Identificador persistido de un hogar.

El token viaja en el link y en la cookie; lo que se guarda es su hash SHA-256.
Este módulo valida el formato del hash y no conoce tokens, cookies ni HTTP.
"""

from __future__ import annotations

import re

ID_RE = re.compile(r"^[0-9a-f]{64}$")


def es_id_valido(hogar_id: object) -> bool:
    """El id persistido siempre es un hash SHA-256 hexadecimal."""
    return isinstance(hogar_id, str) and ID_RE.fullmatch(hogar_id) is not None
