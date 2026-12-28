"""Contenedor base para guardar comida: heladera o freezer."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.domain.comidas.comida import Comida, se_pueden_combinar
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.errores import (
    ComidaEnUsoError,
    ComidaNoEncontradaError,
    ComidasDistintasError,
    ObjetoInvalidoError,
)
from app.domain.nombres import indice_por_nombre
from app.domain.vencimientos import ordenar_por_vencimiento


@dataclass(slots=True)
class ContenedorComida(ABC):
    """Guarda comida, suma cantidades repetidas y la traslada a otro contenedor."""

    _comidas: list[Comida] = field(default_factory=list)

    @property
    @abstractmethod
    def medio(self) -> MedioConservacion:
        """Medio de conservación que aplica este contenedor."""

    def agregar_comida(self, comida: Comida) -> None:
        """Agrega la comida o suma la cantidad si ya existe con el mismo nombre.

        Una comida pertenece a un solo contenedor. Si se va a combinar, la
        comida entrante no se modifica: solo cambia la que ya estaba guardada.
        """
        if not isinstance(comida, Comida):
            raise ObjetoInvalidoError("Solo se pueden agregar comidas")
        existente = self.get_comida_por_nombre(comida.get_nombre())
        if existente is not None:
            if existente is comida:
                raise ComidaEnUsoError("Esta comida ya está guardada en este contenedor")
            existente.combinar_con(comida)
            return
        comida._asignar_contenedor(self)
        comida.actualizar_vencimiento_estimado(self.medio)
        self._comidas.append(comida)

    def restaurar_comida(self, comida: Comida) -> None:
        """Guarda una comida ya persistida sin recalcular su vencimiento.

        Es la operación inversa a `agregar_comida()` al cargar datos: la fecha
        guardada se respeta y se reconstruye la pertenencia al contenedor.
        """
        if not isinstance(comida, Comida):
            raise ObjetoInvalidoError("Solo se pueden restaurar comidas")
        comida._asignar_contenedor(self)
        self._comidas.append(comida)

    def get_comidas(self) -> list[Comida]:
        """Devuelve una copia de la lista para no exponer el estado interno."""
        return list(self._comidas)

    def get_comidas_ordenadas_por_vencimiento(self) -> list[Comida]:
        """Devuelve una copia ordenada: vencen primero, sin fecha al final."""
        return ordenar_por_vencimiento(
            self._comidas, lambda comida: comida.get_fecha_vencimiento()
        )

    def get_comida_por_nombre(self, nombre: str) -> Comida | None:
        """Busca una comida por nombre, sin importar mayúsculas ni espacios."""
        indice = indice_por_nombre(self._comidas, nombre, Comida.get_nombre)
        return self._comidas[indice] if indice is not None else None

    def quitar_comida(self, nombre: str) -> Comida:
        """Saca una comida del contenedor y la devuelve."""
        indice = indice_por_nombre(self._comidas, nombre, Comida.get_nombre)
        if indice is None:
            raise ComidaNoEncontradaError(f"No hay comida llamada '{nombre}' en el contenedor")
        comida = self._comidas[indice]
        comida._liberar_contenedor(self)
        return self._comidas.pop(indice)

    def mover_comida(self, nombre: str, destino: ContenedorComida) -> Comida:
        """Quita la comida de este contenedor y la guarda en el destino.

        Si la fecha era estimada, el destino la recalcula para su medio.
        Si el destino ya tiene comida del mismo nombre, se suma la cantidad.
        """
        if not isinstance(destino, ContenedorComida):
            raise ObjetoInvalidoError("El destino debe ser un contenedor de comida")
        comida = self._buscar_comida_o_fallar(nombre)
        # Mover a donde ya está no cambia nada: sacarla y volver a guardarla
        # podía dejarla afuera si algo fallaba en el medio.
        if destino is self:
            return comida
        destino._validar_agregado(comida)
        self._quitar_por_identidad(comida)

        # Si el destino ya tiene esa comida, se van a combinar. La fecha del
        # medio de origen no debe ganarle a la del medio destino: se recalcula
        # primero para que la comparación sea entre plazas del mismo medio.
        if destino.get_comida_por_nombre(comida.get_nombre()) is not None:
            comida.actualizar_vencimiento_estimado(destino.medio)

        destino.agregar_comida(comida)
        return comida

    def _validar_agregado(self, comida: Comida) -> None:
        existente = self.get_comida_por_nombre(comida.get_nombre())
        if existente is None or existente is comida or se_pueden_combinar(existente, comida):
            return
        if existente.get_unidad() is not comida.get_unidad():
            raise ComidasDistintasError(
                f"Ya hay «{existente.get_nombre()}» en el destino con otra unidad: "
                f"{existente.get_unidad().value} no es lo mismo que {comida.get_unidad().value}"
            )
        raise ComidasDistintasError("Ya hay comida con ese nombre pero de otro tipo")

    def _buscar_comida_o_fallar(self, nombre: str) -> Comida:
        comida = self.get_comida_por_nombre(nombre)
        if comida is None:
            raise ComidaNoEncontradaError(f"No hay comida llamada '{nombre}' en el contenedor")
        return comida

    def _quitar_por_identidad(self, comida: Comida) -> None:
        for indice, existente in enumerate(self._comidas):
            if existente is comida:
                self._comidas.pop(indice)
                comida._liberar_contenedor(self)
                return
