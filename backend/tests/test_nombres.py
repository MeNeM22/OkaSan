"""Tests de la regla compartida para comparar nombres."""

import pytest

from app.domain.errores import NombreInvalidoError
from app.domain.nombres import (
    indice_por_nombre,
    mismo_nombre,
    normalizar_nombre,
    validar_texto_no_vacio,
)


def test_normalizar_nombre_ignora_mayusculas_y_espacios_laterales():
    assert normalizar_nombre("  Vacio  ") == "vacio"


def test_normalizar_nombre_ignora_espacios_intermedios():
    assert normalizar_nombre("Va cio") == normalizar_nombre("Vacio") == "vacio"


def test_normalizar_nombre_ignora_cualquier_tipo_de_espacio():
    assert normalizar_nombre("Va\tcio\n") == "vacio"


def test_mismo_nombre_usa_la_misma_regla_que_la_busqueda():
    assert mismo_nombre(" Va cio ", "VACIO") is True
    assert mismo_nombre("Manzanas", "Peras") is False


def test_indice_por_nombre_encuentra_y_devuelve_none_si_falta():
    nombres = ["Manzanas", "Peras"]

    assert indice_por_nombre(nombres, " per as ", str) == 1
    assert indice_por_nombre(nombres, "Bananas", str) is None


def test_validar_texto_no_vacio_recorta_y_falla_con_el_error_elegido():
    assert validar_texto_no_vacio("  Ana ", NombreInvalidoError, "El nombre") == "Ana"

    with pytest.raises(NombreInvalidoError, match="El nombre debe ser texto"):
        validar_texto_no_vacio(123, NombreInvalidoError, "El nombre")

    with pytest.raises(NombreInvalidoError, match="El nombre no puede estar vacío"):
        validar_texto_no_vacio("   ", NombreInvalidoError, "El nombre")
