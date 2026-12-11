"""Aparato: una heladera, un freezer o los dos, con un nombre del hogar.

El usuario identifica cada equipo por un nombre («Heladera cocina», «Freezer
garage»). El id es corto y estable para que renombrar no rompa los formularios.
Cada compartimiento reutiliza los contenedores de siempre: `Heladera` y
`Freezer`.
"""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, field

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.contenedor_comida import ContenedorComida
from app.domain.errores import NombreInvalidoError, ObjetoInvalidoError
from app.domain.freezer import Freezer
from app.domain.heladera import Heladera
from app.domain.nombres import validar_texto_no_vacio

LONGITUD_MAXIMA_NOMBRE = 40
LONGITUD_ID = 8
ID_RE = re.compile(r"^[0-9a-f]{8}$")
NOMBRE_POR_DEFECTO = "Heladera"

DESCRIPCION_POR_MEDIOS: dict[frozenset[MedioConservacion], str] = {
    frozenset({MedioConservacion.REFRIGERADA, MedioConservacion.CONGELADA}): "Frío y freezer",
    frozenset({MedioConservacion.REFRIGERADA}): "Solo frío",
    frozenset({MedioConservacion.CONGELADA}): "Solo freezer",
}


def generar_id() -> str:
    """Un id corto para el aparato; no cambia cuando cambia el nombre."""
    return secrets.token_hex(LONGITUD_ID // 2)


def es_id_de_aparato_valido(valor: object) -> bool:
    """Acepta solo ids con el formato que genera `generar_id`."""
    return isinstance(valor, str) and ID_RE.fullmatch(valor) is not None


@dataclass(slots=True)
class Aparato:
    """Un equipo del hogar con uno o dos compartimientos."""

    _nombre: str
    _id: str = field(default_factory=generar_id)
    _frio: Heladera | None = None
    _freezer: Freezer | None = None

    def __post_init__(self) -> None:
        self.renombrar(self._nombre)
        if not es_id_de_aparato_valido(self._id):
            raise ObjetoInvalidoError(f"El id del aparato no es válido: {self._id!r}")
        if self._frio is not None and not isinstance(self._frio, Heladera):
            raise ObjetoInvalidoError("El compartimiento de frío debe ser una Heladera")
        if self._freezer is not None and not isinstance(self._freezer, Freezer):
            raise ObjetoInvalidoError("El compartimiento de freezer debe ser un Freezer")
        if self._frio is None and self._freezer is None:
            raise ObjetoInvalidoError("Un aparato tiene que tener frío, freezer o los dos")

    @classmethod
    def crear(
        cls,
        nombre: str,
        *,
        id: str | None = None,
        frio: bool = True,
        freezer: bool = True,
    ) -> Aparato:
        """Crea un aparato con los compartimientos elegidos."""
        if not frio and not freezer:
            raise ObjetoInvalidoError("Elegí frío, freezer o los dos")
        return cls(
            _nombre=nombre,
            _id=id if id is not None else generar_id(),
            _frio=Heladera() if frio else None,
            _freezer=Freezer() if freezer else None,
        )

    def get_id(self) -> str:
        return self._id

    def get_nombre(self) -> str:
        return self._nombre

    def renombrar(self, nombre: object) -> None:
        """Cambia el nombre del aparato, sin dejarlo vacío ni demasiado largo."""
        recortado = validar_texto_no_vacio(
            nombre, NombreInvalidoError, "El nombre del aparato"
        )
        if len(recortado) > LONGITUD_MAXIMA_NOMBRE:
            raise NombreInvalidoError(
                f"El nombre del aparato no puede tener más de {LONGITUD_MAXIMA_NOMBRE} caracteres"
            )
        self._nombre = recortado

    def contenedores(self) -> dict[MedioConservacion, ContenedorComida]:
        """Los compartimientos que tiene, indexados por su medio."""
        contenedores: dict[MedioConservacion, ContenedorComida] = {}
        if self._frio is not None:
            contenedores[MedioConservacion.REFRIGERADA] = self._frio
        if self._freezer is not None:
            contenedores[MedioConservacion.CONGELADA] = self._freezer
        return contenedores

    def get_medios(self) -> tuple[MedioConservacion, ...]:
        return tuple(self.contenedores())

    def tiene(self, medio: MedioConservacion) -> bool:
        return MedioConservacion(medio) in self.contenedores()

    def get_contenedor(self, medio: MedioConservacion) -> ContenedorComida:
        """Devuelve el compartimiento del medio pedido o falla si no lo tiene."""
        medio_validado = MedioConservacion(medio)
        contenedor = self.contenedores().get(medio_validado)
        if contenedor is None:
            raise ObjetoInvalidoError(
                f"«{self._nombre}» no tiene el compartimiento {medio_validado.value}"
            )
        return contenedor

    def descripcion(self) -> str:
        """Texto corto para la pantalla: «Frío y freezer», «Solo frío»..."""
        return DESCRIPCION_POR_MEDIOS[frozenset(self.get_medios())]

    def cantidad_comidas(self) -> int:
        return sum(len(contenedor.get_comidas()) for contenedor in self.contenedores().values())

    def esta_vacio(self) -> bool:
        return self.cantidad_comidas() == 0
