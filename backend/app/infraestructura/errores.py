"""Errores de la infraestructura, separados de los errores del dominio."""


class ErrorDeDatosGuardados(Exception):
    """Los datos guardados no se pueden leer o no tienen el formato esperado."""
