"""Vocabulario en español que la voz reconoce.

Traduce las palabras que dice una persona a los valores del dominio: heladera y
freezer a `MedioConservacion`, los alimentos a `TipoComida` y los números
dichos con letras a enteros. También limpia acentos, signos y muletillas, así
el resto de la voz trabaja siempre con el mismo texto normalizado.
"""

from __future__ import annotations

import re
import unicodedata

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida

# Palabras que no aportan al comando y solo ensucian el nombre.
MULETILLAS = re.compile(
    r"\b(?:por favor|porfa|che|dale|okasan|oka|eh|bueno|hola|escucha|atiende)\b"
)

SIGNOS = re.compile(r"[^a-z0-9\s]")
ESPACIOS = re.compile(r"\s+")

MEDIO_POR_PALABRA: dict[str, MedioConservacion] = {
    "heladera": MedioConservacion.REFRIGERADA,
    "heladerita": MedioConservacion.REFRIGERADA,
    "heladeras": MedioConservacion.REFRIGERADA,
    "nevera": MedioConservacion.REFRIGERADA,
    "refri": MedioConservacion.REFRIGERADA,
    "refrigerador": MedioConservacion.REFRIGERADA,
    "refrigeradora": MedioConservacion.REFRIGERADA,
    "frigo": MedioConservacion.REFRIGERADA,
    "frigorifico": MedioConservacion.REFRIGERADA,
    "freezer": MedioConservacion.CONGELADA,
    "freezers": MedioConservacion.CONGELADA,
    "congelador": MedioConservacion.CONGELADA,
    "congeladora": MedioConservacion.CONGELADA,
    "congelado": MedioConservacion.CONGELADA,
    "congelados": MedioConservacion.CONGELADA,
}

# Alimentos comunes. No hace falta que estén todos: lo que no aparece queda
# como `TipoComida.OTRO`, que es un valor válido del dominio.
TIPO_POR_PALABRA: dict[str, TipoComida] = {
    # frutas
    "manzana": TipoComida.FRUTA,
    "banana": TipoComida.FRUTA,
    "platano": TipoComida.FRUTA,
    "naranja": TipoComida.FRUTA,
    "mandarina": TipoComida.FRUTA,
    "pera": TipoComida.FRUTA,
    "durazno": TipoComida.FRUTA,
    "frutilla": TipoComida.FRUTA,
    "uva": TipoComida.FRUTA,
    "limon": TipoComida.FRUTA,
    "palta": TipoComida.FRUTA,
    "kiwi": TipoComida.FRUTA,
    "sandia": TipoComida.FRUTA,
    "melon": TipoComida.FRUTA,
    # verduras
    "lechuga": TipoComida.VERDURA,
    "tomate": TipoComida.VERDURA,
    "cebolla": TipoComida.VERDURA,
    "zanahoria": TipoComida.VERDURA,
    "papa": TipoComida.VERDURA,
    "batata": TipoComida.VERDURA,
    "zapallo": TipoComida.VERDURA,
    "zucchini": TipoComida.VERDURA,
    "calabacin": TipoComida.VERDURA,
    "morron": TipoComida.VERDURA,
    "ajo": TipoComida.VERDURA,
    "apio": TipoComida.VERDURA,
    "brocoli": TipoComida.VERDURA,
    "espinaca": TipoComida.VERDURA,
    "acelga": TipoComida.VERDURA,
    "choclo": TipoComida.VERDURA,
    "pepino": TipoComida.VERDURA,
    # carnes
    "carne": TipoComida.CARNE,
    "bife": TipoComida.CARNE,
    "asado": TipoComida.CARNE,
    "pollo": TipoComida.CARNE,
    "milanesa": TipoComida.CARNE,
    "cerdo": TipoComida.CARNE,
    "chorizo": TipoComida.CARNE,
    "jamon": TipoComida.CARNE,
    "hamburguesa": TipoComida.CARNE,
    # pescados
    "pescado": TipoComida.PESCADO,
    "merluza": TipoComida.PESCADO,
    "atun": TipoComida.PESCADO,
    "salmon": TipoComida.PESCADO,
    "camaron": TipoComida.PESCADO,
    # pastas
    "pasta": TipoComida.PASTA,
    "fideo": TipoComida.PASTA,
    "fideos": TipoComida.PASTA,
    "tallarin": TipoComida.PASTA,
    "raviol": TipoComida.PASTA,
    "noquis": TipoComida.PASTA,
    "arroz": TipoComida.PASTA,
    # lácteos
    "leche": TipoComida.LACTEO,
    "yogur": TipoComida.LACTEO,
    "yogurt": TipoComida.LACTEO,
    "queso": TipoComida.LACTEO,
    "manteca": TipoComida.LACTEO,
    "crema": TipoComida.LACTEO,
    "ricota": TipoComida.LACTEO,
    "huevo": TipoComida.LACTEO,
}

NUMEROS_POR_PALABRA: dict[str, int] = {
    "cero": 0,
    "un": 1,
    "uno": 1,
    "una": 1,
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
    "once": 11,
    "doce": 12,
    "trece": 13,
    "catorce": 14,
    "quince": 15,
    "dieciseis": 16,
    "diecisiete": 17,
    "dieciocho": 18,
    "diecinueve": 19,
    "veinte": 20,
    "treinta": 30,
    "cuarenta": 40,
    "cincuenta": 50,
    "sesenta": 60,
    "setenta": 70,
    "ochenta": 80,
    "noventa": 90,
    "cien": 100,
    "ciento": 100,
}

# "Medio" dicho como cantidad aproximada: no entra en un entero, así que se
# guarda una unidad y se avisa.
FRACCIONES = frozenset({"medio", "media", "unmedio", "mediaunidad"})


def normalizar(texto: str) -> str:
    """Pasa el texto a minúsculas sin acentos, signos ni espacios de más."""
    sin_tildes = "".join(
        letra
        for letra in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(letra) != "Mn"
    )
    return ESPACIOS.sub(" ", SIGNOS.sub(" ", sin_tildes)).strip()


def limpiar(texto: str) -> str:
    """Normaliza y saca las muletillas que no forman parte del comando."""
    return ESPACIOS.sub(" ", MULETILLAS.sub(" ", normalizar(texto))).strip()


def palabras(texto: str) -> list[str]:
    """Devuelve las palabras normalizadas del texto."""
    return normalizar(texto).split()


def _variantes(palabra: str) -> tuple[str, ...]:
    """La palabra y sus formas sin plural, para no repetir cada entrada."""
    singular = palabra.removesuffix("s")
    sin_es = palabra.removesuffix("es")
    return (palabra, singular, sin_es)


def _buscar[V](tabla: dict[str, V], palabra: str) -> V | None:
    for variante in _variantes(palabra):
        if variante in tabla:
            return tabla[variante]
    return None


def medio_de(palabra: str) -> MedioConservacion | None:
    """El medio que nombra una palabra, si es heladera o freezer."""
    return _buscar(MEDIO_POR_PALABRA, normalizar(palabra))


def tipo_de(palabra: str) -> TipoComida | None:
    """El tipo de comida que nombra una palabra, si se conoce."""
    return _buscar(TIPO_POR_PALABRA, normalizar(palabra))


def tipo_de_alimento(texto: str) -> TipoComida | None:
    """Busca el primer alimento conocido dentro de una frase."""
    for palabra in palabras(texto):
        tipo = tipo_de(palabra)
        if tipo is not None:
            return tipo
    return None


def numero_de(palabra: str) -> int | None:
    """Lee un número dicho con letras o escrito con dígitos."""
    limpia = normalizar(palabra)
    if not limpia:
        return None
    if limpia.isdigit():
        return int(limpia)
    return NUMEROS_POR_PALABRA.get(limpia)


def es_numero(palabra: str) -> bool:
    """Indica si la palabra empieza una cantidad."""
    return numero_de(palabra) is not None or palabra in FRACCIONES
