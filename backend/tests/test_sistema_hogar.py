"""Tests del servicio de aplicación: carga al arrancar y guarda cada cambio."""

from datetime import date

import pytest

from app.adaptadores.errores import ErrorDeDatosGuardados
from app.domain.comidas import Carne, Fruta
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.errores import ObjetoInvalidoError, TareaYaExisteError
from app.domain.estado import Estado
from app.domain.tareas import EstadoTarea, Persona, Tarea
from app.sistemas import SistemaHogar
from tests.ayudas import HOGAR_TEST, RepositorioQueFalla, archivo_de, repositorio_de


def test_carga_el_estado_guardado_al_arrancar(tmp_path):
    repositorio = repositorio_de(tmp_path)
    estado = Estado()
    estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    repositorio.guardar(estado, HOGAR_TEST, 0)

    servicio = SistemaHogar(repositorio, HOGAR_TEST)

    assert servicio.get_estado().heladera.get_comida_por_nombre("Bife") is not None


def test_sin_archivo_empieza_vacio_y_no_guarda_hasta_un_cambio(tmp_path):
    repositorio = repositorio_de(tmp_path)
    servicio = SistemaHogar(repositorio, HOGAR_TEST)

    assert servicio.get_comidas(MedioConservacion.REFRIGERADA) == []
    assert servicio.get_tareas() == []
    assert not (archivo_de(tmp_path)).exists()

    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))

    assert repositorio.cargar(HOGAR_TEST) is not None


def test_existe_distingue_un_hogar_guardado_de_uno_nuevo(tmp_path):
    repositorio = repositorio_de(tmp_path)
    servicio = SistemaHogar(repositorio, HOGAR_TEST)

    assert servicio.existe() is False

    servicio.guardar()

    assert archivo_de(tmp_path).exists()
    assert servicio.existe() is True
    assert SistemaHogar(repositorio, HOGAR_TEST).existe() is True


def test_existe_tambien_es_cierto_despues_de_un_cambio(tmp_path):
    servicio = SistemaHogar(repositorio_de(tmp_path), HOGAR_TEST)

    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))

    assert servicio.existe() is True


def test_agregar_comida_guarda_automaticamente(tmp_path):
    repositorio = repositorio_de(tmp_path)
    servicio = SistemaHogar(repositorio, HOGAR_TEST)

    comida = servicio.agregar_comida(
        lambda: Carne.crear(nombre="Bife", cantidad=2),
        medio=MedioConservacion.REFRIGERADA,
    )

    guardada = repositorio.cargar(HOGAR_TEST)[0].heladera.get_comida_por_nombre("Bife")
    assert comida.get_cantidad() == 2
    assert guardada.get_cantidad() == 2


def test_agregar_comida_exige_una_funcion_que_la_creen(tmp_path):
    servicio = SistemaHogar(repositorio_de(tmp_path), HOGAR_TEST)

    with pytest.raises(ObjetoInvalidoError):
        servicio.agregar_comida(
            Carne.crear(nombre="Bife", cantidad=1),
            medio=MedioConservacion.REFRIGERADA,
        )


def test_los_datos_viejos_con_nombres_equivalentes_se_fusionan_al_guardar(tmp_path):
    repositorio = repositorio_de(tmp_path)
    estado = Estado()
    estado.freezer.restaurar_comida(Carne.crear(nombre="Vacio", cantidad=2))
    estado.freezer.restaurar_comida(Carne.crear(nombre="Va cio", cantidad=1))
    repositorio.guardar(estado, HOGAR_TEST, 0)

    servicio = SistemaHogar(repositorio, HOGAR_TEST)
    servicio.agregar_comida(
        lambda: Carne.crear(nombre="Vacio", cantidad=1),
        medio=MedioConservacion.CONGELADA,
    )

    guardadas = SistemaHogar(repositorio, HOGAR_TEST).get_comidas(MedioConservacion.CONGELADA)
    assert len(guardadas) == 1
    assert guardadas[0].get_cantidad() == 4


def test_mover_y_quitar_comida_guardan(tmp_path):
    repositorio = repositorio_de(tmp_path)
    servicio = SistemaHogar(repositorio, HOGAR_TEST)
    servicio.agregar_comida(
        lambda: Fruta.crear(nombre="Manzanas", cantidad=1),
        medio=MedioConservacion.REFRIGERADA,
    )

    servicio.mover_comida(
        "Manzanas",
        desde=MedioConservacion.REFRIGERADA,
        hacia=MedioConservacion.CONGELADA,
    )
    despues_de_mover = repositorio.cargar(HOGAR_TEST)[0]
    assert despues_de_mover.heladera.get_comidas() == []
    assert despues_de_mover.freezer.get_comida_por_nombre("Manzanas") is not None

    servicio.quitar_comida("Manzanas", medio=MedioConservacion.CONGELADA)
    assert repositorio.cargar(HOGAR_TEST)[0].freezer.get_comidas() == []


def test_cambios_de_estado_de_tarea_guardan(tmp_path):
    repositorio = repositorio_de(tmp_path)
    servicio = SistemaHogar(repositorio, HOGAR_TEST)
    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))

    servicio.cambiar_estado_tarea("barrer", "en_curso")
    assert (
        repositorio.cargar(HOGAR_TEST)[0].tareas.get_tarea_por_nombre("Barrer").get_estado()
        is EstadoTarea.EN_CURSO
    )

    servicio.marcar_como_hecha("BARRER")
    assert (
        repositorio.cargar(HOGAR_TEST)[0].tareas.get_tarea_por_nombre("Barrer").get_estado()
        is EstadoTarea.HECHA
    )

    servicio.quitar_tarea("Barrer")
    assert repositorio.cargar(HOGAR_TEST)[0].tareas.get_tareas() == []


def test_cambios_de_responsable_guardan(tmp_path):
    repositorio = repositorio_de(tmp_path)
    servicio = SistemaHogar(repositorio, HOGAR_TEST)
    ana = Persona.crear(nombre="Ana")
    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))

    servicio.asignar_responsable("Barrer", ana)
    guardada = repositorio.cargar(HOGAR_TEST)[0].tareas.get_tarea_por_nombre("Barrer")
    assert guardada.get_responsable().get_nombre() == "Ana"

    servicio.quitar_responsable("Barrer")
    guardada = repositorio.cargar(HOGAR_TEST)[0].tareas.get_tarea_por_nombre("Barrer")
    assert guardada.get_responsable() is None


def test_editar_tarea_guarda_nombre_responsable_y_fecha(tmp_path):
    repositorio = repositorio_de(tmp_path)
    servicio = SistemaHogar(repositorio, HOGAR_TEST)
    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))

    servicio.editar_tarea(
        "Barrer",
        nuevo_nombre="Barrer el patio",
        responsable=Persona.crear(nombre="Ana"),
        fecha_limite=date(2026, 12, 1),
    )

    guardada = repositorio.cargar(HOGAR_TEST)[0].tareas.get_tarea_por_nombre(
        "Barrer el patio"
    )
    assert guardada.get_responsable().get_nombre() == "Ana"
    assert guardada.get_fecha_limite() == date(2026, 12, 1)
    assert (
        repositorio.cargar(HOGAR_TEST)[0].tareas.get_tarea_por_nombre("Barrer") is None
    )

    servicio.editar_tarea(
        "Barrer el patio",
        nuevo_nombre="Barrer el patio",
        responsable=None,
        fecha_limite=None,
    )

    guardada = repositorio.cargar(HOGAR_TEST)[0].tareas.get_tarea_por_nombre(
        "Barrer el patio"
    )
    assert guardada.get_responsable() is None
    assert guardada.get_fecha_limite() is None


def test_una_operacion_que_falla_no_guarda(tmp_path):
    ruta = archivo_de(tmp_path)
    repositorio = repositorio_de(tmp_path)
    servicio = SistemaHogar(repositorio, HOGAR_TEST)
    servicio.agregar_tarea(Tarea.crear(nombre="Barrer"))
    contenido_antes = ruta.read_bytes()

    with pytest.raises(TareaYaExisteError):
        servicio.agregar_tarea(Tarea.crear(nombre=" barrer "))

    assert ruta.read_bytes() == contenido_antes


def test_el_servicio_exige_un_repositorio_valido():
    with pytest.raises(ObjetoInvalidoError):
        SistemaHogar("datos.json", HOGAR_TEST)


def test_el_servicio_exige_que_cargar_devuelva_un_estado():
    class RepositorioRaro:
        def cargar(self, hogar_id: str) -> object:
            return {"heladera": []}

        def guardar(self, estado: Estado, hogar_id: str, version_esperada: int) -> int:
            return version_esperada + 1

    with pytest.raises(ObjetoInvalidoError):
        SistemaHogar(RepositorioRaro(), HOGAR_TEST)


def test_el_servicio_rechaza_una_version_invalida():
    class RepositorioConVersionRara:
        def cargar(self, hogar_id: str) -> object:
            return Estado(), "uno"

        def guardar(self, estado: Estado, hogar_id: str, version_esperada: int) -> int:
            return version_esperada + 1

    with pytest.raises(ObjetoInvalidoError):
        SistemaHogar(RepositorioConVersionRara(), HOGAR_TEST)


def test_un_fallo_al_guardar_se_propaga():
    servicio = SistemaHogar(RepositorioQueFalla(), HOGAR_TEST)

    with pytest.raises(ErrorDeDatosGuardados, match="no se pudo guardar"):
        servicio.agregar_tarea(
            Tarea.crear(nombre="Barrer", fecha_limite=date(2026, 12, 1))
        )


def test_dos_servicios_de_distintos_hogares_no_se_pisan(tmp_path):
    repositorio = repositorio_de(tmp_path)
    otro_hogar = "b" * 64
    primero = SistemaHogar(repositorio, HOGAR_TEST)
    segundo = SistemaHogar(repositorio, otro_hogar)

    primero.agregar_comida(
        lambda: Carne.crear(nombre="Bife", cantidad=1),
        medio=MedioConservacion.REFRIGERADA,
    )

    assert segundo.get_comidas(MedioConservacion.REFRIGERADA) == []

    segundo.agregar_comida(
        lambda: Carne.crear(nombre="Bife", cantidad=3),
        medio=MedioConservacion.REFRIGERADA,
    )

    assert primero.get_comidas(MedioConservacion.REFRIGERADA)[0].get_cantidad() == 1
    assert segundo.get_comidas(MedioConservacion.REFRIGERADA)[0].get_cantidad() == 3


def test_el_servicio_rechaza_un_id_de_hogar_invalido(tmp_path):
    with pytest.raises(ObjetoInvalidoError):
        SistemaHogar(repositorio_de(tmp_path), "malo")
