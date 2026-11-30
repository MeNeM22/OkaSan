"""Reglas compartidas para validar y comparar nombres en el dominio."""

from __future__ import annotations

from collections.abc import Callable

from app.domain.errores import DominioError


def normalizar_nombre(nombre: str) -> str:
    """Devuelve el nombre sin espacios y en minúsculas estables.

    Se quitan también los espacios intermedios: "Va cio" y "Vacio" son el
    mismo nombre para el hogar.
    """
    return "".join(nombre.split()).casefold()


def mismo_nombre(uno: str, otro: str) -> bool:
    """Compara dos nombres con la misma regla de normalización."""
    return normalizar_nombre(uno) == normalizar_nombre(otro)


def indice_por_nombre[T](
    objetos: list[T], nombre: str, obtener_nombre: Callable[[T], str]
) -> int | None:
    """Índice del objeto con ese nombre normalizado, o None si no está."""
    buscado = normalizar_nombre(nombre)
    for indice, objeto in enumerate(objetos):
        if normalizar_nombre(obtener_nombre(objeto)) == buscado:
            return indice
    return None


def validar_texto_no_vacio(valor: object, error: type[DominioError], etiqueta: str) -> str:
    """Devuelve el texto recortado o falla con el error del objeto dueño."""
    if not isinstance(valor, str):
        raise error(f"{etiqueta} debe ser texto")
    nombre = valor.strip()
    if not nombre:
        raise error(f"{etiqueta} no puede estar vacío")
    return nombre
