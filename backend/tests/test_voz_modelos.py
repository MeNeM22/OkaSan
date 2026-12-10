"""Tests de las propuestas: objetos válidos y campos coherentes con su acción."""

from datetime import date

import pytest

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida
from app.domain.errores import (
    CantidadInvalidaError,
    NombreInvalidoError,
    ObjetoInvalidoError,
)
from app.voz.modelos import Accion, Propuesta


def propuesta_de_comida(**cambios) -> Propuesta:
    datos = {
        "accion": Accion.AGREGAR_COMIDA,
        "nombre": "Yogur",
        "cantidad": 2,
        "medio": MedioConservacion.REFRIGERADA,
        "tipo": TipoComida.LACTEO,
    }
    return Propuesta(**{**datos, **cambios})


def test_propuesta_de_comida_valida_normaliza_el_nombre():
    propuesta = propuesta_de_comida(nombre="  yogur  ")

    assert propuesta.nombre == "yogur"
    assert propuesta.cantidad == 2


def test_propuesta_guarda_los_avisos_como_tupla():
    propuesta = propuesta_de_comida(avisos=["Asumí heladera"])

    assert propuesta.avisos == ("Asumí heladera",)


def test_propuesta_sin_nombre_falla():
    with pytest.raises(NombreInvalidoError):
        propuesta_de_comida(nombre="   ")


def test_propuesta_con_cantidad_cero_falla():
    with pytest.raises(CantidadInvalidaError):
        propuesta_de_comida(cantidad=0)


def test_propuesta_con_fecha_que_no_es_fecha_falla():
    with pytest.raises(ObjetoInvalidoError):
        propuesta_de_comida(fecha_limite="2026-12-10")


def test_comida_sin_medio_falla():
    with pytest.raises(ObjetoInvalidoError):
        propuesta_de_comida(medio=None)


def test_comida_sin_cantidad_falla():
    with pytest.raises(ObjetoInvalidoError):
        propuesta_de_comida(cantidad=None)


def test_comida_que_ademas_mueve_falla():
    with pytest.raises(ObjetoInvalidoError):
        propuesta_de_comida(hacia=MedioConservacion.CONGELADA)


def test_mover_necesita_origen_y_destino():
    with pytest.raises(ObjetoInvalidoError):
        Propuesta(accion=Accion.MOVER_COMIDA, nombre="Leche")


def test_mover_al_mismo_lugar_falla():
    with pytest.raises(ObjetoInvalidoError):
        Propuesta(
            accion=Accion.MOVER_COMIDA,
            nombre="Leche",
            desde=MedioConservacion.REFRIGERADA,
            hacia=MedioConservacion.REFRIGERADA,
        )


def test_mover_valido_guarda_los_dos_medios():
    propuesta = Propuesta(
        accion=Accion.MOVER_COMIDA,
        nombre="Leche",
        desde=MedioConservacion.REFRIGERADA,
        hacia=MedioConservacion.CONGELADA,
    )

    assert propuesta.desde is MedioConservacion.REFRIGERADA
    assert propuesta.hacia is MedioConservacion.CONGELADA


def test_tarea_con_medio_falla():
    with pytest.raises(ObjetoInvalidoError):
        Propuesta(
            accion=Accion.AGREGAR_TAREA,
            nombre="Comprar detergente",
            medio=MedioConservacion.REFRIGERADA,
        )


def test_tarea_acepta_fecha_y_responsable():
    propuesta = Propuesta(
        accion=Accion.AGREGAR_TAREA,
        nombre="Limpiar el baño",
        fecha_limite=date(2026, 12, 11),
        responsable="Ana",
    )

    assert propuesta.fecha_limite == date(2026, 12, 11)
    assert propuesta.responsable == "Ana"


def test_marcar_hecha_no_acepta_otros_datos():
    with pytest.raises(ObjetoInvalidoError):
        Propuesta(
            accion=Accion.MARCAR_HECHA,
            nombre="Lavar los platos",
            fecha_limite=date(2026, 12, 11),
        )


def test_accion_desconocida_falla():
    with pytest.raises(ObjetoInvalidoError):
        Propuesta(accion="borrar_todo", nombre="Leche")
