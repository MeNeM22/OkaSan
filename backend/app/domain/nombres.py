"""Reglas compartidas para comparar nombres en el dominio."""


def normalizar_nombre(nombre: str) -> str:
    """Devuelve el nombre sin espacios y en minúsculas estables.

    Se quitan también los espacios intermedios: "Va cio" y "Vacio" son el
    mismo nombre para el hogar.
    """
    return "".join(nombre.split()).casefold()
