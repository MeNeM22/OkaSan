"""Identidad de un hogar: un token opaco que viaja en el link.

El token completo solo vive en el link y en la cookie. Lo que se persiste es su
hash, así un volcado de la base no permite entrar a ningún hogar.
"""

from __future__ import annotations

import hashlib
import re
import secrets
from urllib.parse import parse_qs, urlparse

LONGITUD_TOKEN = 16  # bytes → 22 caracteres url-safe, ~128 bits de entropía
NOMBRE_COOKIE = "okasan_hogar"
PARAMETRO_LINK = "hogar"
RUTA_INICIO = "/web"

TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{22}$")
ID_RE = re.compile(r"^[0-9a-f]{64}$")


def generar_token() -> str:
    """Crea un token nuevo para un hogar."""
    return secrets.token_urlsafe(LONGITUD_TOKEN)


def es_token_valido(token: object) -> bool:
    """Acepta solo tokens con el formato que genera `generar_token`."""
    return isinstance(token, str) and TOKEN_RE.fullmatch(token) is not None


def hash_token(token: str) -> str:
    """Clave con la que se guarda el hogar en la base de datos."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def token_desde_entrada(texto: str) -> str | None:
    """Acepta un token suelto, `hogar=TOKEN` o un link completo con `?hogar=`."""
    valor = texto.strip()
    if es_token_valido(valor):
        return valor
    consulta = urlparse(valor).query or valor
    candidato = parse_qs(consulta).get(PARAMETRO_LINK, [""])[0]
    return candidato if es_token_valido(candidato) else None


def es_id_valido(hogar_id: object) -> bool:
    """El id persistido siempre es un hash SHA-256 hexadecimal."""
    return isinstance(hogar_id, str) and ID_RE.fullmatch(hogar_id) is not None
