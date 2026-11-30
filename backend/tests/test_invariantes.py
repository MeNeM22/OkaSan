"""Una validación rechazada no debe dejar los objetos a medias.

Las comprobaciones de qué entra y qué no entra ya viven en los tests de cada
clase. Acá solo se verifica que, al fallar, el objeto siga siendo el mismo.
"""

import pytest

from app.domain.comidas import Carne
from app.domain.errores import (
    CantidadInvalidaError,
    EstadoInvalidoError,
    ResponsableInvalidoError,
)
from app.domain.tareas import Persona, Tarea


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
