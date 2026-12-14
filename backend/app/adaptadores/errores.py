"""Errores de los adaptadores de salida, separados de los del dominio."""


class ErrorDeDatosGuardados(Exception):
    """Los datos guardados no se pueden leer o no tienen el formato esperado."""
