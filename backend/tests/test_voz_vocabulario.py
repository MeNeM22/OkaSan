"""Tests del vocabulario que usa la voz para entender lo que se dicta."""

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida
from app.voz.vocabulario import (
    es_numero,
    limpiar,
    medio_de,
    normalizar,
    numero_de,
    palabras,
    tipo_de,
    tipo_de_alimento,
)


def test_normalizar_saca_tildes_mayusculas_y_signos():
    assert normalizar("¡Agregá LECHE, por favor!") == "agrega leche por favor"


def test_normalizar_junta_espacios_de_mas():
    assert normalizar("  dos   yogures \n") == "dos yogures"


def test_limpiar_saca_muletillas_sin_tocar_el_resto():
    assert limpiar("Che, OkaSan, agregá leche por favor") == "agrega leche"


def test_palabras_devuelve_la_frase_normalizada_en_partes():
    assert palabras("Dos yogures") == ["dos", "yogures"]


def test_medio_de_entiende_los_nombres_de_cada_compartimiento():
    assert medio_de("heladera") is MedioConservacion.REFRIGERADA
    assert medio_de("Nevera") is MedioConservacion.REFRIGERADA
    assert medio_de("freezer") is MedioConservacion.CONGELADA
    assert medio_de("congelador") is MedioConservacion.CONGELADA


def test_medio_de_devuelve_none_si_no_es_un_medio():
    assert medio_de("mesa") is None


def test_tipo_de_entiende_singular_y_plural():
    assert tipo_de("manzana") is TipoComida.FRUTA
    assert tipo_de("manzanas") is TipoComida.FRUTA
    assert tipo_de("yogures") is TipoComida.LACTEO


def test_tipo_de_alimento_encuentra_el_alimento_dentro_de_la_frase():
    assert tipo_de_alimento("dos yogures") is TipoComida.LACTEO
    assert tipo_de_alimento("carne picada") is TipoComida.CARNE
    assert tipo_de_alimento("detergente") is None


def test_numero_de_lee_letras_y_digitos():
    assert numero_de("dos") == 2
    assert numero_de("Doce") == 12
    assert numero_de("7") == 7
    assert numero_de("papa") is None


def test_es_numero_reconoce_tambien_las_fracciones():
    assert es_numero("tres") is True
    assert es_numero("medio") is True
    assert es_numero("leche") is False
