"""Reglas compartidas para comparar nombres en el dominio."""


def normalizar_nombre(nombre: str) -> str:
    """Devuelve el nombre sin espacios laterales y en minúsculas estables."""
    return nombre.strip().casefold()
