"""Estado completo del hogar: lo que se guarda y se carga junto.

No es una clase del dominio: es una foto de los agregados que existen hoy
(aparatos con sus compartimientos y lista de tareas) para poder persistirlos de
una sola vez.

Un hogar tiene uno o más aparatos. Cada aparato se llama como el usuario quiera
y puede tener frío, freezer o los dos.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.aparato import NOMBRE_POR_DEFECTO, Aparato
from app.domain.comidas.comida import Comida
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.contenedor_comida import ContenedorComida
from app.domain.errores import NombreInvalidoError, ObjetoInvalidoError
from app.domain.nombres import mismo_nombre
from app.domain.tareas import ListaDeTareas


@dataclass(slots=True)
class Estado:
    """El conjunto de datos del hogar en un momento dado."""

    aparatos: list[Aparato] = field(
        default_factory=lambda: [Aparato.crear(NOMBRE_POR_DEFECTO)]
    )
    tareas: ListaDeTareas = field(default_factory=ListaDeTareas)

    def __post_init__(self) -> None:
        if not isinstance(self.aparatos, list) or not self.aparatos:
            raise ObjetoInvalidoError("El hogar necesita al menos un aparato")
        if not all(isinstance(aparato, Aparato) for aparato in self.aparatos):
            raise ObjetoInvalidoError("Los aparatos del hogar deben ser Aparato")
        if len({aparato.get_id() for aparato in self.aparatos}) != len(self.aparatos):
            raise ObjetoInvalidoError("Hay dos aparatos con el mismo id")
        if len({aparato.get_nombre().casefold() for aparato in self.aparatos}) != len(
            self.aparatos
        ):
            raise ObjetoInvalidoError("Hay dos aparatos con el mismo nombre")
        if not isinstance(self.tareas, ListaDeTareas):
            raise ObjetoInvalidoError("Las tareas deben ser una ListaDeTareas")

    def get_aparatos(self) -> list[Aparato]:
        """Devuelve una copia de la lista para no exponer el estado interno."""
        return list(self.aparatos)

    def get_aparato(self, aparato_id: str) -> Aparato | None:
        for aparato in self.aparatos:
            if aparato.get_id() == aparato_id:
                return aparato
        return None

    def get_aparato_o_fallar(self, aparato_id: str) -> Aparato:
        aparato = self.get_aparato(aparato_id)
        if aparato is None:
            raise ObjetoInvalidoError(f"No existe un aparato con id '{aparato_id}'")
        return aparato

    def agregar_aparato(self, aparato: Aparato) -> None:
        """Agrega un equipo nuevo; no permite repetir id ni nombre."""
        if not isinstance(aparato, Aparato):
            raise ObjetoInvalidoError("Solo se pueden agregar aparatos")
        if self.get_aparato(aparato.get_id()) is not None:
            raise ObjetoInvalidoError("Ya hay un aparato con ese id")
        self._validar_nombre_disponible(aparato.get_nombre())
        self.aparatos.append(aparato)

    def renombrar_aparato(self, aparato_id: str, nombre: object) -> Aparato:
        aparato = self.get_aparato_o_fallar(aparato_id)
        self._validar_nombre_disponible(nombre, excepto=aparato)
        aparato.renombrar(nombre)
        return aparato

    def quitar_aparato(self, aparato_id: str) -> Aparato:
        """Saca un aparato vacío; el hogar no puede quedarse sin equipos."""
        if len(self.aparatos) == 1:
            raise ObjetoInvalidoError("El hogar necesita al menos un aparato")
        aparato = self.get_aparato_o_fallar(aparato_id)
        if not aparato.esta_vacio():
            raise ObjetoInvalidoError(
                f"«{aparato.get_nombre()}» todavía tiene comidas. Sacalas o movelas primero."
            )
        self.aparatos.remove(aparato)
        return aparato

    def nombre_para_nuevo_aparato(self, base: str = NOMBRE_POR_DEFECTO) -> str:
        """Un nombre libre: «Heladera», «Heladera 2», «Heladera 3»..."""
        if not self._nombre_ocupado(base):
            return base
        numero = 2
        while self._nombre_ocupado(f"{base} {numero}"):
            numero += 1
        return f"{base} {numero}"

    def get_contenedor(self, medio: MedioConservacion) -> ContenedorComida:
        """Primer compartimiento del medio pedido, para la API de siempre."""
        medio_validado = MedioConservacion(medio)
        for aparato in self.aparatos:
            if aparato.tiene(medio_validado):
                return aparato.get_contenedor(medio_validado)
        raise ObjetoInvalidoError(
            f"Ningún aparato del hogar tiene el compartimiento {medio_validado.value}"
        )

    def total_comidas(self, medio: MedioConservacion) -> int:
        """Suma las comidas del medio en todos los aparatos."""
        medio_validado = MedioConservacion(medio)
        return sum(
            len(aparato.get_contenedor(medio_validado).get_comidas())
            for aparato in self.aparatos
            if aparato.tiene(medio_validado)
        )

    def get_comidas(self, medio: MedioConservacion) -> list[Comida]:
        """Todas las comidas del medio, de todos los aparatos."""
        medio_validado = MedioConservacion(medio)
        return [
            comida
            for aparato in self.aparatos
            if aparato.tiene(medio_validado)
            for comida in aparato.get_contenedor(medio_validado).get_comidas()
        ]

    @property
    def heladera(self) -> ContenedorComida:
        """Compatibilidad: el primer compartimiento de frío del hogar."""
        return self.get_contenedor(MedioConservacion.REFRIGERADA)

    @property
    def freezer(self) -> ContenedorComida:
        """Compatibilidad: el primer compartimiento de freezer del hogar."""
        return self.get_contenedor(MedioConservacion.CONGELADA)

    def _nombre_ocupado(self, nombre: object, excepto: Aparato | None = None) -> bool:
        if not isinstance(nombre, str):
            raise NombreInvalidoError("El nombre del aparato debe ser texto")
        return any(
            aparato is not excepto and mismo_nombre(aparato.get_nombre(), nombre)
            for aparato in self.aparatos
        )

    def _validar_nombre_disponible(
        self, nombre: object, excepto: Aparato | None = None
    ) -> None:
        if self._nombre_ocupado(nombre, excepto):
            raise NombreInvalidoError(f"Ya hay un aparato llamado «{str(nombre).strip()}»")

