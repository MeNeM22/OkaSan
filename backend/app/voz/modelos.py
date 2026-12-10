"""Propuesta: lo que la voz entendió, todavía sin guardar nada.

Una propuesta es un objeto válido por sí mismo: si no se puede ejecutar (un
mover sin destino, una comida sin medio) falla al construirse y nunca llega a
la vista previa.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida
from app.domain.errores import (
    CantidadInvalidaError,
    NombreInvalidoError,
    ObjetoInvalidoError,
)
from app.domain.nombres import validar_texto_no_vacio

# Lo mismo que acepta el campo de la web y la API: una frase, no un texto.
LONGITUD_MAXIMA_DE_FRASE = 300


class Accion(StrEnum):
    """Qué haría OkaSan si se confirma la propuesta."""

    AGREGAR_COMIDA = "agregar_comida"
    AGREGAR_TAREA = "agregar_tarea"
    MOVER_COMIDA = "mover_comida"
    MARCAR_HECHA = "marcar_hecha"


@dataclass(frozen=True, slots=True)
class Propuesta:
    """Un comando interpretado, listo para mostrar y confirmar."""

    accion: Accion
    nombre: str
    cantidad: int | None = None
    medio: MedioConservacion | None = None
    tipo: TipoComida | None = None
    fecha_limite: date | None = None
    responsable: str | None = None
    desde: MedioConservacion | None = None
    hacia: MedioConservacion | None = None
    avisos: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        nombre = validar_texto_no_vacio(
            self.nombre, NombreInvalidoError, "El nombre de la propuesta"
        )
        object.__setattr__(self, "nombre", nombre)
        object.__setattr__(self, "accion", self._accion_valida())
        object.__setattr__(self, "avisos", tuple(self.avisos))

        if self.cantidad is not None and (
            isinstance(self.cantidad, bool)
            or not isinstance(self.cantidad, int)
            or self.cantidad <= 0
        ):
            raise CantidadInvalidaError("La cantidad debe ser mayor a cero")
        if self.fecha_limite is not None and not isinstance(self.fecha_limite, date):
            raise ObjetoInvalidoError("La fecha límite debe ser una fecha")
        if self.responsable is not None:
            responsable = validar_texto_no_vacio(
                self.responsable, NombreInvalidoError, "El nombre del responsable"
            )
            object.__setattr__(self, "responsable", responsable)

        self._validar_campos()

    def _accion_valida(self) -> Accion:
        try:
            return Accion(self.accion)
        except ValueError as exc:
            raise ObjetoInvalidoError(f"Acción de voz desconocida: {self.accion}") from exc

    def _validar_campos(self) -> None:
        """Cada acción acepta solo los datos que puede usar."""
        if self.accion is Accion.AGREGAR_COMIDA:
            if self.cantidad is None:
                raise ObjetoInvalidoError("Una comida necesita una cantidad")
            if self.medio is None:
                raise ObjetoInvalidoError("Una comida necesita heladera o freezer")
            if self.desde is not None or self.hacia is not None:
                raise ObjetoInvalidoError("Agregar una comida no mueve nada")
            return

        if self.accion is Accion.MOVER_COMIDA:
            if self.desde is None or self.hacia is None:
                raise ObjetoInvalidoError("Mover una comida necesita origen y destino")
            if self.desde is self.hacia:
                raise ObjetoInvalidoError("El origen y el destino son el mismo lugar")
            if self.cantidad is not None or self.tipo is not None:
                raise ObjetoInvalidoError("Mover una comida no cambia su cantidad ni su tipo")
            return

        if self.accion is Accion.AGREGAR_TAREA:
            if self.cantidad is not None or self.tipo is not None or self.medio is not None:
                raise ObjetoInvalidoError("Una tarea no tiene cantidad, tipo ni medio")
            return

        # MARCAR_HECHA: solo necesita el nombre.
        if (
            self.cantidad is not None
            or self.medio is not None
            or self.tipo is not None
            or self.fecha_limite is not None
            or self.responsable is not None
        ):
            raise ObjetoInvalidoError("Marcar como hecha no cambia otros datos")
