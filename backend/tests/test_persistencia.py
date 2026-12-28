"""Tests de persistencia: ida y vuelta del dominio sin perder invariantes."""

import json
from datetime import date

import pytest

from app.adaptadores.errores import ConflictoDeVersionError, ErrorDeDatosGuardados
from app.adaptadores.mapper import VERSION_FORMATO, estado_a_datos
from app.domain.aparato import Aparato
from app.domain.comidas import Carne, Fruta, Pescado
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.errores import ComidaEnUsoError, ObjetoInvalidoError
from app.domain.estado import Estado
from app.domain.puertos import RepositorioEstado
from app.domain.tareas import EstadoTarea, Persona, Tarea
from tests.ayudas import HOGAR_TEST, archivo_de, repositorio_de


def test_el_repositorio_json_cumple_el_puerto(tmp_path):
    assert isinstance(repositorio_de(tmp_path), RepositorioEstado)


def test_el_repositorio_no_guarda_objetos_que_no_sean_estado(tmp_path):
    ruta = archivo_de(tmp_path)

    with pytest.raises(ObjetoInvalidoError):
        repositorio_de(tmp_path).guardar({"heladera": []}, HOGAR_TEST, 0)

    assert not ruta.exists()


def test_sin_archivo_no_hay_estado_guardado(tmp_path):
    assert repositorio_de(tmp_path).cargar(HOGAR_TEST) is None


def test_ida_y_vuelta_conserva_comidas_contenedores_y_tareas(tmp_path):
    repositorio = repositorio_de(tmp_path)
    estado = Estado()

    bife = Carne.crear(nombre="Bife", fecha_vencimiento=date(2027, 1, 15), cantidad=2)
    manzanas = Fruta.crear(nombre="Manzanas", cantidad=3, temporada="otoño")
    merluza = Pescado.crear(nombre="Merluza", cantidad=1, origen="mar")
    estado.heladera.agregar_comida(bife)
    estado.freezer.agregar_comida(manzanas)
    estado.freezer.agregar_comida(merluza)

    ana = Persona.crear(nombre="Ana")
    estado.tareas.agregar_tarea(
        Tarea.crear(
            nombre="Sacar la basura",
            responsable=ana,
            fecha_limite=date(2026, 12, 1),
        )
    )
    assert repositorio.guardar(estado, HOGAR_TEST, 0) == 1

    cargado, revision = repositorio.cargar(HOGAR_TEST)

    assert revision == 1
    assert cargado is not None
    bife_guardado = cargado.heladera.get_comida_por_nombre("bife")
    assert isinstance(bife_guardado, Carne)
    assert bife_guardado.get_cantidad() == 2
    assert bife_guardado.get_fecha_vencimiento() == date(2027, 1, 15)
    assert bife_guardado.get_fecha_es_estimada() is False

    manzanas_guardadas = cargado.freezer.get_comida_por_nombre("Manzanas")
    assert isinstance(manzanas_guardadas, Fruta)
    assert manzanas_guardadas.get_temporada() == "otoño"
    merluza_guardada = cargado.freezer.get_comida_por_nombre("Merluza")
    assert isinstance(merluza_guardada, Pescado)
    assert merluza_guardada.get_origen() == "mar"

    tarea_guardada = cargado.tareas.get_tarea_por_nombre("sacar la basura")
    assert tarea_guardada.get_estado() is EstadoTarea.PENDIENTE
    assert tarea_guardada.get_responsable().get_nombre() == "Ana"
    assert tarea_guardada.get_fecha_limite() == date(2026, 12, 1)
    assert cargado.tareas.get_tareas_por_responsable(Persona.crear(nombre="ana")) == [
        tarea_guardada
    ]


def test_la_fecha_estimada_no_se_recalcula_al_cargar(tmp_path):
    repositorio = repositorio_de(tmp_path)
    estado = Estado()
    fruta = Fruta.crear(nombre="Manzanas", cantidad=1)
    estado.heladera.agregar_comida(fruta)
    fecha_guardada = fruta.get_fecha_vencimiento()
    repositorio.guardar(estado, HOGAR_TEST, 0)

    cargado, _ = repositorio.cargar(HOGAR_TEST)
    fruta_cargada = cargado.heladera.get_comida_por_nombre("Manzanas")

    assert fruta_cargada.get_fecha_vencimiento() == fecha_guardada
    assert fruta_cargada.get_fecha_es_estimada() is True


def test_la_comida_cargada_vuelve_a_pertenecer_a_un_contenedor(tmp_path):
    repositorio = repositorio_de(tmp_path)
    estado = Estado()
    estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    repositorio.guardar(estado, HOGAR_TEST, 0)

    cargado, _ = repositorio.cargar(HOGAR_TEST)
    bife = cargado.heladera.get_comida_por_nombre("Bife")

    with pytest.raises(ComidaEnUsoError):
        cargado.heladera.agregar_comida(bife)

    movida = cargado.heladera.mover_comida("Bife", cargado.freezer)
    assert movida is bife
    assert cargado.heladera.get_comidas() == []
    assert cargado.freezer.get_comidas() == [bife]


def test_el_json_no_guarda_el_contenedor_pero_si_los_datos_propios(tmp_path):
    ruta = archivo_de(tmp_path)
    estado = Estado()
    estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    estado.freezer.agregar_comida(Pescado.crear(nombre="Merluza", cantidad=1, origen="mar"))
    repositorio_de(tmp_path).guardar(estado, HOGAR_TEST, 0)

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    bife = datos["aparatos"][0]["refrigerada"][0]
    merluza = datos["aparatos"][0]["congelada"][0]

    assert datos["version"] == VERSION_FORMATO
    assert bife["tipo"] == "carne"
    assert bife["cantidad"] == 1
    assert merluza["origen"] == "mar"
    assert "contenedor" not in bife
    assert "contenedor" not in merluza


def test_cada_guardado_sube_la_revision_del_json(tmp_path):
    ruta = archivo_de(tmp_path)
    repositorio = repositorio_de(tmp_path)

    assert repositorio.guardar(Estado(), HOGAR_TEST, 0) == 1
    assert json.loads(ruta.read_text(encoding="utf-8"))["revision"] == 1

    estado, revision = repositorio.cargar(HOGAR_TEST)
    assert revision == 1
    assert repositorio.guardar(estado, HOGAR_TEST, revision) == 2
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos["revision"] == 2
    assert datos["version"] == VERSION_FORMATO
    assert repositorio.cargar(HOGAR_TEST)[1] == 2


def test_un_archivo_sin_revision_vale_cero(tmp_path):
    ruta = archivo_de(tmp_path)
    ruta.write_text(json.dumps(estado_a_datos(Estado())), encoding="utf-8")
    repositorio = repositorio_de(tmp_path)

    estado, revision = repositorio.cargar(HOGAR_TEST)

    assert revision == 0
    assert estado is not None
    assert repositorio.guardar(estado, HOGAR_TEST, 0) == 1
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    assert datos["revision"] == 1
    assert datos["version"] == VERSION_FORMATO


def test_una_revision_invalida_se_rechaza(tmp_path):
    ruta = archivo_de(tmp_path)
    datos = estado_a_datos(Estado())
    datos["revision"] = "uno"
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados, match="revisión"):
        repositorio_de(tmp_path).cargar(HOGAR_TEST)


def test_guardar_con_una_revision_vieja_no_escribe(tmp_path):
    ruta = archivo_de(tmp_path)
    repositorio = repositorio_de(tmp_path)
    repositorio.guardar(Estado(), HOGAR_TEST, 0)
    contenido_antes = ruta.read_bytes()
    estado = Estado()
    estado.tareas.agregar_tarea(Tarea.crear(nombre="Barrer"))

    with pytest.raises(ConflictoDeVersionError, match="Otra persona cambió el hogar"):
        repositorio.guardar(estado, HOGAR_TEST, 0)

    assert ruta.read_bytes() == contenido_antes
    cargado, revision = repositorio.cargar(HOGAR_TEST)
    assert revision == 1
    assert cargado.tareas.get_tareas() == []


def test_escritura_atomica_no_deja_archivos_temporales(tmp_path):
    ruta = archivo_de(tmp_path)
    repositorio = repositorio_de(tmp_path)

    repositorio.guardar(Estado(), HOGAR_TEST, 0)

    assert ruta.exists()
    assert list(tmp_path.glob("*.tmp")) == []


def test_un_json_roto_se_rechaza_con_error_claro(tmp_path):
    ruta = archivo_de(tmp_path)
    ruta.write_text("{ esto no es json", encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados):
        repositorio_de(tmp_path).cargar(HOGAR_TEST)


def test_una_version_desconocida_se_rechaza(tmp_path):
    ruta = archivo_de(tmp_path)
    datos = estado_a_datos(Estado())
    datos["version"] = VERSION_FORMATO + 1
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados, match="Versión de datos"):
        repositorio_de(tmp_path).cargar(HOGAR_TEST)


def test_comidas_equivalentes_en_el_json_se_fusionan_al_cargar(tmp_path):
    ruta = archivo_de(tmp_path)
    datos = estado_a_datos(Estado())
    datos["aparatos"][0]["congelada"] = [
        {
            "nombre": "Vacio",
            "fecha_vencimiento": "2027-03-27",
            "cantidad": 2,
            "tipo": "carne",
            "fecha_es_estimada": True,
        },
        {
            "nombre": "Va cio",
            "fecha_vencimiento": "2027-03-27",
            "cantidad": 1,
            "tipo": "carne",
            "fecha_es_estimada": True,
        },
    ]
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    estado, _ = repositorio_de(tmp_path).cargar(HOGAR_TEST)

    comidas = estado.freezer.get_comidas()
    assert len(comidas) == 1
    assert comidas[0].get_nombre() == "Vacio"
    assert comidas[0].get_cantidad() == 3
    assert comidas[0].get_fecha_vencimiento() == date(2027, 3, 27)


def test_comidas_repetidas_con_tipos_distintos_se_rechazan(tmp_path):
    ruta = archivo_de(tmp_path)
    datos = estado_a_datos(Estado())
    datos["aparatos"][0]["refrigerada"] = [
        {
            "nombre": "Manzanas",
            "fecha_vencimiento": None,
            "cantidad": 1,
            "tipo": "fruta",
            "fecha_es_estimada": False,
        },
        {
            "nombre": "Manzanas",
            "fecha_vencimiento": None,
            "cantidad": 1,
            "tipo": "carne",
            "fecha_es_estimada": False,
        },
    ]
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados, match="mismo nombre y tipo"):
        repositorio_de(tmp_path).cargar(HOGAR_TEST)


def test_un_campo_faltante_se_rechaza(tmp_path):
    ruta = archivo_de(tmp_path)
    datos = estado_a_datos(Estado())
    datos["aparatos"][0]["refrigerada"] = [{"nombre": "Bife", "tipo": "carne"}]
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados, match="fecha_vencimiento"):
        repositorio_de(tmp_path).cargar(HOGAR_TEST)


def test_cada_hogar_guarda_su_propio_estado(tmp_path):
    repositorio = repositorio_de(tmp_path)
    otro_hogar = "b" * 64
    estado = Estado()
    estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    repositorio.guardar(estado, HOGAR_TEST, 0)

    assert repositorio.cargar(otro_hogar) is None

    otro_estado = Estado()
    otro_estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=5))
    repositorio.guardar(otro_estado, otro_hogar, 0)

    guardado, _ = repositorio.cargar(HOGAR_TEST)
    guardado_otro, _ = repositorio.cargar(otro_hogar)
    assert guardado.heladera.get_comidas()[0].get_cantidad() == 1
    assert guardado_otro.heladera.get_comidas()[0].get_cantidad() == 5


def test_el_repositorio_rechaza_ids_de_hogar_invalidos(tmp_path):
    repositorio = repositorio_de(tmp_path)

    with pytest.raises(ObjetoInvalidoError):
        repositorio.cargar("../otro")
    with pytest.raises(ObjetoInvalidoError):
        repositorio.guardar(Estado(), "../otro", 0)


def test_ida_y_vuelta_con_dos_aparatos_conserva_nombre_id_y_compartimientos(tmp_path):
    repositorio = repositorio_de(tmp_path)
    estado = Estado()
    cocina = estado.get_aparatos()[0]
    estado.renombrar_aparato(cocina.get_id(), "Heladera cocina")
    garage = Aparato.crear("Freezer garage", frio=False)
    estado.agregar_aparato(garage)
    cocina.get_contenedor(MedioConservacion.REFRIGERADA).agregar_comida(
        Carne.crear(nombre="Bife", cantidad=1)
    )
    garage.get_contenedor(MedioConservacion.CONGELADA).agregar_comida(
        Fruta.crear(nombre="Manzanas", cantidad=2)
    )
    repositorio.guardar(estado, HOGAR_TEST, 0)

    cargado, _ = repositorio.cargar(HOGAR_TEST)
    cocina_cargada, garage_cargado = cargado.get_aparatos()

    assert [aparato.get_nombre() for aparato in cargado.get_aparatos()] == [
        "Heladera cocina",
        "Freezer garage",
    ]
    assert cocina_cargada.get_id() == cocina.get_id()
    assert cocina_cargada.get_contenedor(
        MedioConservacion.REFRIGERADA
    ).get_comida_por_nombre("Bife") is not None
    assert garage_cargado.tiene(MedioConservacion.REFRIGERADA) is False
    assert garage_cargado.get_contenedor(
        MedioConservacion.CONGELADA
    ).get_comida_por_nombre("Manzanas") is not None
    assert cargado.total_comidas(MedioConservacion.CONGELADA) == 1


def test_los_datos_de_la_version_uno_se_migran_a_un_solo_aparato(tmp_path):
    ruta = archivo_de(tmp_path)
    datos_viejos = {
        "version": 1,
        "heladera": [
            {
                "nombre": "Bife",
                "fecha_vencimiento": "2027-01-15",
                "cantidad": 2,
                "tipo": "carne",
                "fecha_es_estimada": False,
            }
        ],
        "freezer": [
            {
                "nombre": "Manzanas",
                "fecha_vencimiento": None,
                "cantidad": 3,
                "tipo": "fruta",
                "fecha_es_estimada": True,
            }
        ],
        "tareas": [],
    }
    ruta.write_text(json.dumps(datos_viejos), encoding="utf-8")

    estado, revision = repositorio_de(tmp_path).cargar(HOGAR_TEST)
    [aparato] = estado.get_aparatos()

    assert revision == 0
    assert aparato.get_nombre() == "Heladera"
    assert aparato.tiene(MedioConservacion.REFRIGERADA)
    assert aparato.tiene(MedioConservacion.CONGELADA)
    assert aparato.get_contenedor(
        MedioConservacion.REFRIGERADA
    ).get_comida_por_nombre("Bife").get_cantidad() == 2
    assert aparato.get_contenedor(
        MedioConservacion.CONGELADA
    ).get_comida_por_nombre("Manzanas").get_cantidad() == 3


def test_al_guardar_un_hogar_migrado_se_escribe_la_version_nueva(tmp_path):
    ruta = archivo_de(tmp_path)
    repositorio = repositorio_de(tmp_path)
    ruta.write_text(
        json.dumps(
            {
                "version": 1,
                "heladera": [],
                "freezer": [
                    {
                        "nombre": "Vacio",
                        "fecha_vencimiento": None,
                        "cantidad": 1,
                        "tipo": "carne",
                        "fecha_es_estimada": True,
                    }
                ],
                "tareas": [],
            }
        ),
        encoding="utf-8",
    )

    estado, revision = repositorio.cargar(HOGAR_TEST)
    repositorio.guardar(estado, HOGAR_TEST, revision)
    datos = json.loads(ruta.read_text(encoding="utf-8"))

    assert datos["version"] == VERSION_FORMATO
    assert datos["revision"] == 1
    assert datos["aparatos"][0]["nombre"] == "Heladera"
    assert "refrigerada" in datos["aparatos"][0]
    assert datos["aparatos"][0]["congelada"][0]["nombre"] == "Vacio"
