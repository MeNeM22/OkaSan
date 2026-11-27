"""Heladera: contenedor de comida, con las reglas de qué guarda y cómo."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.errores import ComidaNoEncontradaError
from app.domain.heladera.comida import Comida
from app.domain.nombres import normalizar_nombre


@dataclass(slots=True)
class Heladera:
    """Guarda comida. Si una comida ya está, suma la cantidad en vez de duplicarla."""

    _comidas: list[Comida] = field(default_factory=list)

    def agregar_comida(self, comida: Comida) -> None:
        """Agrega una comida o incrementa la cantidad si ya existe con el mismo nombre y tipo."""
        nombre = normalizar_nombre(comida.get_nombre())
        for existente in self._comidas:
            if normalizar_nombre(existente.get_nombre()) == nombre:
                existente.combinar_con(comida)
                return
        self._comidas.append(comida)

    def get_comidas(self) -> list[Comida]:
        """Devuelve una copia de la lista para no exponer el estado interno."""
        return list(self._comidas)

    def get_comida_por_nombre(self, nombre: str) -> Comida | None:
        """Busca una comida por nombre, sin importar mayúsculas ni espacios."""
        buscado = normalizar_nombre(nombre)
        for comida in self._comidas:
            if normalizar_nombre(comida.get_nombre()) == buscado:
                return comida
        return None

    def quitar_comida(self, nombre: str) -> Comida:
        """Saca una comida de la heladera y la devuelve."""
        buscado = normalizar_nombre(nombre)
        for indice, comida in enumerate(self._comidas):
            if normalizar_nombre(comida.get_nombre()) == buscado:
                return self._comidas.pop(indice)
        raise ComidaNoEncontradaError(f"No hay comida llamada '{nombre}' en la heladera")
