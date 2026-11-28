"""Matriz de construcciones y mutaciones que no deben dejar objetos inválidos.

Cada caso se prueba por igual usando el constructor, `crear()` o `restaurar()`:
la validación vive en el objeto, no en quien lo llama.
"""

import pytest

from app.domain.comidas import Carne, Comida, Fruta, Pescado, Verdura
from app.domain.errores import (
    CantidadInvalidaError,
    ComidasDistintasError,
    DatoOpcionalInvalidoError,
    EstadoInvalidoError,
    FechaEstimadaInvalidaError,
    FechaLimiteInvalidaError,
    FechaVencimientoInvalidaError,
    NombreInvalidoError,
    ObjetoInvalidoError,
    ResponsableInvalidoError,
)
from app.domain.heladera import Heladera
from app.domain.tareas import ListaDeTareas, Persona, Tarea
from app.estado import Estado


@pytest.mark.parametrize(
    ("crear_objeto", "error"),
    [
        pytest.param(lambda: Comida("", None, 1), NombreInvalidoError, id="comida-sin-nombre"),
        pytest.param(
            lambda: Comida.crear(nombre=" ", cantidad=1),
            NombreInvalidoError,
            id="crear-comida-sin-nombre",
        ),
        pytest.param(
            lambda: Comida.restaurar(nombre=123, fecha_vencimiento=None, cantidad=1),
            NombreInvalidoError,
            id="restaurar-comida-nombre-no-texto",
        ),
        pytest.param(
            lambda: Comida.crear(nombre="Manzanas", cantidad=0),
            CantidadInvalidaError,
            id="crear-comida-cantidad-cero",
        ),
        pytest.param(
            lambda: Comida.crear(nombre="Manzanas", cantidad=-2),
            CantidadInvalidaError,
            id="crear-comida-cantidad-negativa",
        ),
        pytest.param(
            lambda: Comida.crear(nombre="Manzanas", cantidad=True),
            CantidadInvalidaError,
            id="crear-comida-cantidad-booleana",
        ),
        pytest.param(
            lambda: Comida.crear(nombre="Manzanas", cantidad="2"),
            CantidadInvalidaError,
            id="crear-comida-cantidad-texto",
        ),
        pytest.param(
            lambda: Comida("Manzanas", "2026-12-10", 1),
            FechaVencimientoInvalidaError,
            id="comida-vencimiento-texto",
        ),
        pytest.param(
            lambda: Comida.restaurar(
                nombre="Manzanas",
                fecha_vencimiento=None,
                cantidad=1,
                fecha_es_estimada="sí",
            ),
            FechaEstimadaInvalidaError,
            id="restaurar-comida-fecha-estimada-texto",
        ),
        pytest.param(
            lambda: Fruta("Manzanas", None, 1, 123),
            DatoOpcionalInvalidoError,
            id="fruta-temporada-no-texto",
        ),
        pytest.param(
            lambda: Fruta.crear(nombre="Manzanas", cantidad=1, temporada=123),
            DatoOpcionalInvalidoError,
            id="crear-fruta-temporada-no-texto",
        ),
        pytest.param(
            lambda: Verdura.crear(nombre="Espinacas", cantidad=1, temporada=123),
            DatoOpcionalInvalidoError,
            id="crear-verdura-temporada-no-texto",
        ),
        pytest.param(
            lambda: Pescado.crear(nombre="Merluza", cantidad=1, origen=123),
            DatoOpcionalInvalidoError,
            id="crear-pescado-origen-no-texto",
        ),
        pytest.param(
            lambda: Fruta.restaurar(
                nombre="Manzanas", fecha_vencimiento=None, cantidad=1, temporada=123
            ),
            DatoOpcionalInvalidoError,
            id="restaurar-fruta-temporada-no-texto",
        ),
        pytest.param(
            lambda: Pescado.restaurar(
                nombre="Merluza", fecha_vencimiento=None, cantidad=1, origen=123
            ),
            DatoOpcionalInvalidoError,
            id="restaurar-pescado-origen-no-texto",
        ),
        pytest.param(lambda: Persona(123), NombreInvalidoError, id="persona-nombre-no-texto"),
        pytest.param(
            lambda: Persona.crear(nombre="   "), NombreInvalidoError, id="crear-persona-vacia"
        ),
        pytest.param(
            lambda: Tarea(123, "pendiente", None, None),
            NombreInvalidoError,
            id="tarea-nombre-no-texto",
        ),
        pytest.param(
            lambda: Tarea.crear(nombre="Barrer", estado="otro"),
            EstadoInvalidoError,
            id="crear-tarea-estado-desconocido",
        ),
        pytest.param(
            lambda: Tarea.crear(nombre="Barrer", fecha_limite="2026-12-10"),
            FechaLimiteInvalidaError,
            id="crear-tarea-fecha-limite-texto",
        ),
        pytest.param(
            lambda: Tarea.crear(nombre="Barrer", responsable="Ana"),
            ResponsableInvalidoError,
            id="crear-tarea-responsable-texto",
        ),
        pytest.param(
            lambda: Heladera().agregar_comida("Manzanas"),
            ObjetoInvalidoError,
            id="agregar-comida-que-no-es-comida",
        ),
        pytest.param(
            lambda: ListaDeTareas().agregar_tarea("Barrer"),
            ObjetoInvalidoError,
            id="agregar-tarea-que-no-es-tarea",
        ),
        pytest.param(
            lambda: Estado(heladera="heladera"),
            ObjetoInvalidoError,
            id="estado-contenedor-invalido",
        ),
    ],
)
def test_toda_construccion_invalida_falla(crear_objeto, error):
    with pytest.raises(error):
        crear_objeto()


@pytest.mark.parametrize(
    ("mutar", "error"),
    [
        pytest.param(
            lambda: Comida.crear(nombre="Manzanas", cantidad=1).aumentar_cantidad(0),
            CantidadInvalidaError,
            id="aumentar-cantidad-cero",
        ),
        pytest.param(
            lambda: Comida.crear(nombre="Manzanas", cantidad=1).aumentar_cantidad(-1),
            CantidadInvalidaError,
            id="aumentar-cantidad-negativa",
        ),
        pytest.param(
            lambda: Comida.crear(nombre="Manzanas", cantidad=1).aumentar_cantidad("2"),
            CantidadInvalidaError,
            id="aumentar-cantidad-texto",
        ),
        pytest.param(
            lambda: Tarea.crear(nombre="Barrer").cambiar_estado("otro"),
            EstadoInvalidoError,
            id="cambiar-estado-desconocido",
        ),
        pytest.param(
            lambda: Tarea.crear(nombre="Barrer").asignar_responsable("Ana"),
            ResponsableInvalidoError,
            id="asignar-responsable-texto",
        ),
        pytest.param(
            lambda: Carne.crear(nombre="Bife", cantidad=1).combinar_con(
                Fruta.crear(nombre="Bife", cantidad=1)
            ),
            ComidasDistintasError,
            id="combinar-tipos-distintos",
        ),
    ],
)
def test_toda_mutacion_invalida_falla(mutar, error):
    with pytest.raises(error):
        mutar()


def test_una_mutacion_rechazada_no_cambia_el_objeto():
    comida = Carne.crear(nombre="Bife", cantidad=2)
    tarea = Tarea.crear(nombre="Barrer", responsable=Persona.crear(nombre="Ana"))
    antes = (
        comida.get_cantidad(),
        comida.get_fecha_vencimiento(),
        tarea.get_estado(),
        tarea.get_responsable(),
    )

    with pytest.raises(CantidadInvalidaError):
        comida.aumentar_cantidad(0)
    with pytest.raises(EstadoInvalidoError):
        tarea.cambiar_estado("otro")
    with pytest.raises(ResponsableInvalidoError):
        tarea.asignar_responsable("Luis")

    assert (
        comida.get_cantidad(),
        comida.get_fecha_vencimiento(),
        tarea.get_estado(),
        tarea.get_responsable(),
    ) == antes
