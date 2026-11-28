"""Tests del servicio de aplicación: carga al arrancar y guarda cada cambio."""

from datetime import date

import pytest

from app.domain.comidas import Carne, Fruta
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.errores import ObjetoInvalidoError, TareaYaExisteError
from app.domain.tareas import EstadoTarea, Persona, Tarea
from app.estado import Estado
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.repositorio_json import RepositorioJson
from app.servicio_hogar import ServicioHogar


def _repositorio(tmp_path):
    return RepositorioJson(tmp_path / "datos.json")


def test_carga_el_estado_guardado_al_arrancar(tmp_path):
    repositorio = _repositorio(tmp_path)
    estado = Estado()
    estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    repositorio.guardar(estado)

    servicio = ServicioHogar(repositorio)

    assert servicio.get_estado().heladera.get_comida_por_nombre("Bife") is not None


def test_sin_archivo_empieza_vacio_y_no_guarda_hasta_un_cambio(tmp_path):
    repositorio = _repositorio(tmp_path)
    servicio = ServicioHogar(repositorio)

    assert servicio.get_comidas(MedioConservacion.REFRIGERADA) == []
    assert servicio.get_tareas() == []
    assert not (tmp_path / "datos.json").exists()

    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))

    assert repositorio.cargar() is not None


def test_agregar_comida_guarda_automaticamente(tmp_path):
    repositorio = _repositorio(tmp_path)
    servicio = ServicioHogar(repositorio)

    servicio.agregar_comida(
        Carne.crear(nombre="Bife", cantidad=2),
        medio=MedioConservacion.REFRIGERADA,
    )

    guardada = repositorio.cargar().heladera.get_comida_por_nombre("Bife")
    assert guardada.get_cantidad() == 2


def test_los_datos_viejos_con_nombres_equivalentes_se_fusionan_al_guardar(tmp_path):
    repositorio = _repositorio(tmp_path)
    estado = Estado()
    estado.freezer.restaurar_comida(Carne.crear(nombre="Vacio", cantidad=2))
    estado.freezer.restaurar_comida(Carne.crear(nombre="Va cio", cantidad=1))
    repositorio.guardar(estado)

    servicio = ServicioHogar(repositorio)
    servicio.agregar_comida(
        Carne.crear(nombre="Vacio", cantidad=1),
        medio=MedioConservacion.CONGELADA,
    )

    guardadas = ServicioHogar(repositorio).get_comidas(MedioConservacion.CONGELADA)
    assert len(guardadas) == 1
    assert guardadas[0].get_cantidad() == 4


def test_mover_y_quitar_comida_guardan(tmp_path):
    repositorio = _repositorio(tmp_path)
    servicio = ServicioHogar(repositorio)
    servicio.agregar_comida(
        Fruta.crear(nombre="Manzanas", cantidad=1),
        medio=MedioConservacion.REFRIGERADA,
    )

    servicio.mover_comida(
        "Manzanas",
        desde=MedioConservacion.REFRIGERADA,
        hacia=MedioConservacion.CONGELADA,
    )
    despues_de_mover = repositorio.cargar()
    assert despues_de_mover.heladera.get_comidas() == []
    assert despues_de_mover.freezer.get_comida_por_nombre("Manzanas") is not None

    servicio.quitar_comida("Manzanas", medio=MedioConservacion.CONGELADA)
    assert repositorio.cargar().freezer.get_comidas() == []


def test_cambios_de_estado_de_tarea_guardan(tmp_path):
    repositorio = _repositorio(tmp_path)
    servicio = ServicioHogar(repositorio)
    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))

    servicio.cambiar_estado_tarea("barrer", "en_curso")
    assert (
        repositorio.cargar().tareas.get_tarea_por_nombre("Barrer").get_estado()
        is EstadoTarea.EN_CURSO
    )

    servicio.marcar_como_hecha("BARRER")
    assert (
        repositorio.cargar().tareas.get_tarea_por_nombre("Barrer").get_estado()
        is EstadoTarea.HECHA
    )

    servicio.quitar_tarea("Barrer")
    assert repositorio.cargar().tareas.get_tareas() == []


def test_cambios_de_responsable_guardan(tmp_path):
    repositorio = _repositorio(tmp_path)
    servicio = ServicioHogar(repositorio)
    ana = Persona.crear(nombre="Ana")
    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))

    servicio.asignar_responsable("Barrer", ana)
    guardada = repositorio.cargar().tareas.get_tarea_por_nombre("Barrer")
    assert guardada.get_responsable().get_nombre() == "Ana"

    servicio.quitar_responsable("Barrer")
    guardada = repositorio.cargar().tareas.get_tarea_por_nombre("Barrer")
    assert guardada.get_responsable() is None


def test_una_operacion_que_falla_no_guarda(tmp_path):
    ruta = tmp_path / "datos.json"
    repositorio = RepositorioJson(ruta)
    servicio = ServicioHogar(repositorio)
    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))
    contenido_antes = ruta.read_bytes()

    with pytest.raises(TareaYaExisteError):
        servicio.agregar_tarea(Tarea.crear(nombre=" barrer "))

    assert ruta.read_bytes() == contenido_antes


def test_el_servicio_exige_un_repositorio_valido():
    with pytest.raises(ObjetoInvalidoError):
        ServicioHogar("datos.json")


def test_el_servicio_exige_que_cargar_devuelva_un_estado():
    class RepositorioRaro:
        def cargar(self) -> object:
            return {"heladera": []}

        def guardar(self, estado: Estado) -> None:
            pass

    with pytest.raises(ObjetoInvalidoError):
        ServicioHogar(RepositorioRaro())


def test_un_fallo_al_guardar_se_propaga():
    class RepositorioQueFalla:
        def cargar(self) -> Estado | None:
            return None

        def guardar(self, estado: Estado) -> None:
            raise ErrorDeDatosGuardados("no se pudo guardar")

    servicio = ServicioHogar(RepositorioQueFalla())

    with pytest.raises(ErrorDeDatosGuardados, match="no se pudo guardar"):
        servicio.agregar_tarea(
            Tarea.crear(nombre="Barrer", fecha_limite=date(2026, 12, 1))
        )
