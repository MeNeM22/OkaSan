"""Sistema de aplicación: punto de entrada para usar y guardar el hogar.

Carga el estado al arrancar y guarda después de cada operación de cambio. La
regla es que toda modificación pasa por aquí: el dominio sigue siendo mutable,
pero quien lo usa no tiene que acordarse de llamar a `guardar()`.
"""

from __future__ import annotations

from datetime import date

from app.domain.aparato import Aparato
from app.domain.comidas.comida import Comida
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.contenedor_comida import ContenedorComida
from app.domain.errores import ObjetoInvalidoError, TareaNoEncontradaError
from app.domain.estado import Estado
from app.domain.hogar_id import es_id_valido
from app.domain.puertos import RepositorioEstado
from app.domain.tareas.persona import Persona
from app.domain.tareas.tarea import EstadoTarea, Tarea
from app.domain.vencimientos import ordenar_por_vencimiento


class SistemaHogar:
    """Administra el estado del hogar y lo persiste después de cada cambio."""

    def __init__(self, repositorio: RepositorioEstado, hogar_id: str) -> None:
        if not isinstance(repositorio, RepositorioEstado):
            raise ObjetoInvalidoError("El repositorio debe cumplir RepositorioEstado")
        if not es_id_valido(hogar_id):
            raise ObjetoInvalidoError("El id de hogar no es válido")
        estado = repositorio.cargar(hogar_id)
        if estado is not None and not isinstance(estado, Estado):
            raise ObjetoInvalidoError("El repositorio debe devolver un Estado o None")
        self._repositorio = repositorio
        self._hogar_id = hogar_id
        self._estado = estado if estado is not None else Estado()
        self._existia = estado is not None

    def get_estado(self) -> Estado:
        """Devuelve el estado cargado. No es una copia: refleja los cambios."""
        return self._estado

    def existe(self) -> bool:
        """Indica si el hogar ya tiene un estado guardado."""
        return self._existia

    def guardar(self) -> None:
        """Guarda el estado actual; se usa al crear un hogar vacío."""
        self._guardar()

    def get_comidas(
        self, medio: MedioConservacion, *, aparato_id: str | None = None
    ) -> list[Comida]:
        """Devuelve la copia de comidas de un contenedor."""
        return self._contenedor(medio, aparato_id).get_comidas()

    def get_comidas_ordenadas_por_vencimiento(
        self, medio: MedioConservacion, *, aparato_id: str | None = None
    ) -> list[Comida]:
        """Devuelve las comidas ordenadas: las que vencen antes, primero."""
        return self._contenedor(
            medio, aparato_id
        ).get_comidas_ordenadas_por_vencimiento()

    def agregar_aparato(self, aparato: Aparato) -> Aparato:
        """Suma un equipo al hogar y lo guarda."""
        self._estado.agregar_aparato(aparato)
        self._guardar()
        return aparato

    def renombrar_aparato(self, aparato_id: str, nombre: object) -> Aparato:
        """Cambia el nombre de un equipo y lo guarda."""
        aparato = self._estado.renombrar_aparato(aparato_id, nombre)
        self._guardar()
        return aparato

    def quitar_aparato(self, aparato_id: str) -> Aparato:
        """Saca un equipo vacío y lo guarda."""
        aparato = self._estado.quitar_aparato(aparato_id)
        self._guardar()
        return aparato

    def get_comidas_vencidas(self, fecha_actual: date | None = None) -> list[Comida]:
        """Comidas ya vencidas, de todos los equipos y los dos medios.

        La regla es `Comida.esta_vencida()`: la web no la repite.
        """
        vencidas = [
            comida
            for aparato in self._estado.get_aparatos()
            for medio in aparato.get_medios()
            for comida in aparato.get_contenedor(medio).get_comidas()
            if comida.esta_vencida(fecha_actual)
        ]
        return ordenar_por_vencimiento(vencidas, lambda comida: comida.get_fecha_vencimiento())

    def get_tareas(self) -> list[Tarea]:
        """Devuelve la copia de la lista de tareas."""
        return self._estado.tareas.get_tareas()

    def get_tareas_ordenadas_por_vencimiento(self) -> list[Tarea]:
        """Devuelve las tareas ordenadas por fecha límite."""
        return self._estado.tareas.get_tareas_ordenadas_por_vencimiento()

    def get_tareas_pendientes(self) -> list[Tarea]:
        return self._ordenar_tareas(self._estado.tareas.tareas_pendientes())

    def get_tareas_vencidas(self, fecha_actual: date | None = None) -> list[Tarea]:
        return self._ordenar_tareas(self._estado.tareas.tareas_vencidas(fecha_actual))

    def get_tareas_proximas(self, fecha_actual: date | None = None) -> list[Tarea]:
        return self._ordenar_tareas(self._estado.tareas.tareas_proximas(fecha_actual))

    def agregar_comida(
        self,
        comida: Comida,
        *,
        medio: MedioConservacion,
        aparato_id: str | None = None,
    ) -> None:
        self._contenedor(medio, aparato_id).agregar_comida(comida)
        self._guardar()

    def quitar_comida(
        self, nombre: str, *, medio: MedioConservacion, aparato_id: str | None = None
    ) -> Comida:
        comida = self._contenedor(medio, aparato_id).quitar_comida(nombre)
        self._guardar()
        return comida

    def mover_comida(
        self,
        nombre: str,
        *,
        desde: MedioConservacion,
        hacia: MedioConservacion,
        aparato_id: str | None = None,
    ) -> Comida:
        # Sin aparato indicado, se mueve dentro del primer equipo que tenga
        # ese compartimiento: nunca cruza de un equipo a otro sin avisar.
        destino_id = aparato_id or self._aparato_con(desde)
        comida = self._contenedor(desde, destino_id).mover_comida(
            nombre, self._contenedor(hacia, destino_id)
        )
        self._guardar()
        return comida

    def agregar_tarea(self, tarea: Tarea) -> None:
        self._estado.tareas.agregar_tarea(tarea)
        self._guardar()

    def quitar_tarea(self, nombre: str) -> Tarea:
        tarea = self._estado.tareas.quitar_tarea(nombre)
        self._guardar()
        return tarea

    def marcar_como_hecha(self, nombre: str) -> Tarea:
        tarea = self._estado.tareas.marcar_como_hecha(nombre)
        self._guardar()
        return tarea

    def cambiar_estado_tarea(self, nombre: str, estado: EstadoTarea | str) -> Tarea:
        tarea = self._tarea_o_fallar(nombre)
        tarea.cambiar_estado(estado)
        self._guardar()
        return tarea

    def asignar_responsable(self, nombre: str, persona: Persona) -> Tarea:
        tarea = self._tarea_o_fallar(nombre)
        tarea.asignar_responsable(persona)
        self._guardar()
        return tarea

    def quitar_responsable(self, nombre: str) -> Tarea:
        tarea = self._tarea_o_fallar(nombre)
        tarea.quitar_responsable()
        self._guardar()
        return tarea

    def editar_tarea(
        self,
        nombre: str,
        *,
        nuevo_nombre: str,
        responsable: Persona | None,
        fecha_limite: date | None,
    ) -> Tarea:
        """Cambia nombre, responsable y fecha límite en un solo guardado."""
        self._estado.tareas.renombrar_tarea(nombre, nuevo_nombre)
        tarea = self._tarea_o_fallar(nuevo_nombre)
        tarea.cambiar_fecha_limite(fecha_limite)
        if responsable is None:
            tarea.quitar_responsable()
        else:
            tarea.asignar_responsable(responsable)
        self._guardar()
        return tarea

    def _ordenar_tareas(self, tareas: list[Tarea]) -> list[Tarea]:
        return ordenar_por_vencimiento(tareas, lambda tarea: tarea.get_fecha_limite())

    def _tarea_o_fallar(self, nombre: str) -> Tarea:
        tarea = self._estado.tareas.get_tarea_por_nombre(nombre)
        if tarea is None:
            raise TareaNoEncontradaError(f"No existe la tarea '{nombre}'")
        return tarea

    def _contenedor(
        self, medio: MedioConservacion, aparato_id: str | None = None
    ) -> ContenedorComida:
        if aparato_id is None:
            return self._estado.get_contenedor(medio)
        return self._estado.get_aparato_o_fallar(aparato_id).get_contenedor(medio)

    def _aparato_con(self, medio: MedioConservacion) -> str:
        for aparato in self._estado.get_aparatos():
            if aparato.tiene(medio):
                return aparato.get_id()
        raise ObjetoInvalidoError(
            f"Ningún aparato del hogar tiene el compartimiento {medio.value}"
        )

    def _guardar(self) -> None:
        self._repositorio.guardar(self._estado, self._hogar_id)
        self._existia = True
