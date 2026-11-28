"""Tests de la regla compartida para comparar nombres."""

from app.domain.nombres import normalizar_nombre


def test_normalizar_nombre_ignora_mayusculas_y_espacios_laterales():
    assert normalizar_nombre("  Vacio  ") == "vacio"


def test_normalizar_nombre_ignora_espacios_intermedios():
    assert normalizar_nombre("Va cio") == normalizar_nombre("Vacio") == "vacio"


def test_normalizar_nombre_ignora_cualquier_tipo_de_espacio():
    assert normalizar_nombre("Va\tcio\n") == "vacio"
