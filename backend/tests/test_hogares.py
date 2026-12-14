"""Tests de la identidad de los hogares: token, validación y hash."""

import pytest

from app.adaptadores.identidad import (
    es_token_valido,
    generar_token,
    hash_token,
    token_desde_entrada,
)
from app.domain.hogar_id import es_id_valido


def test_generar_token_da_tokens_distintos_y_validos():
    primero = generar_token()
    segundo = generar_token()

    assert primero != segundo
    for token in (primero, segundo):
        assert es_token_valido(token)
        assert len(token) == 22


@pytest.mark.parametrize(
    "token",
    [None, "", "corto", "a" * 21, "a" * 23, "con espacio", "con/barra", 123],
)
def test_rechaza_tokens_con_formato_invalido(token):
    assert es_token_valido(token) is False


def test_el_hash_es_estable_y_no_contiene_el_token():
    token = generar_token()

    clave = hash_token(token)

    assert clave == hash_token(token)
    assert token not in clave
    assert es_id_valido(clave)


def test_tokens_distintos_producen_claves_distintas():
    assert hash_token(generar_token()) != hash_token(generar_token())


def test_lee_el_token_desde_un_link_completo():
    token = generar_token()

    assert token_desde_entrada(f"https://okasan.onrender.com/web?hogar={token}") == token
    assert token_desde_entrada(f"  https://okasan.onrender.com/web?hogar={token}&x=1  ") == token
    assert token_desde_entrada(f"https://okasan.onrender.com/web?hogar={token}#inicio") == token


@pytest.mark.parametrize("formato", ["{token}", "hogar={token}", "?hogar={token}"])
def test_lee_el_token_suelto_o_la_parte_hogar(formato):
    token = generar_token()

    assert token_desde_entrada(formato.format(token=token)) == token


@pytest.mark.parametrize(
    "texto",
    ["", "   ", "malo", "https://okasan.onrender.com/web", "https://okasan.onrender.com/web?hogar=malo", "hogar="],
)
def test_rechaza_entradas_sin_un_token_valido(texto):
    assert token_desde_entrada(texto) is None


@pytest.mark.parametrize("hogar_id", [None, "", "abc", "..", "../../etc", " abc ", "g" * 64])
def test_rechaza_ids_de_hogar_invalidos(hogar_id):
    assert es_id_valido(hogar_id) is False
