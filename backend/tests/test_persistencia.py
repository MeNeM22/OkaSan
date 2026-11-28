"""Tests de persistencia: ida y vuelta del dominio sin perder invariantes."""

import json
from datetime import date

import pytest

from app.domain.comidas import Carne, Fruta, Pescado
from app.domain.errores import ComidaEnUsoError, ObjetoInvalidoError
from app.domain.tareas import EstadoTarea, Persona, Tarea
from app.estado import Estado
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.mapper import VERSION_FORMATO, estado_a_datos
from app.infraestructura.repositorio_json import RepositorioJson
from app.puertos import RepositorioEstado


def test_el_repositorio_json_cumple_el_puerto(tmp_path):
    assert isinstance(RepositorioJson(tmp_path / "datos.json"), RepositorioEstado)


def test_el_repositorio_no_guarda_objetos_que_no_sean_estado(tmp_path):
    ruta = tmp_path / "datos.json"

    with pytest.raises(ObjetoInvalidoError):
        RepositorioJson(ruta).guardar({"heladera": []})

    assert not ruta.exists()


def test_sin_archivo_no_hay_estado_guardado(tmp_path):
    assert RepositorioJson(tmp_path / "datos.json").cargar() is None


def test_ida_y_vuelta_conserva_comidas_contenedores_y_tareas(tmp_path):
    ruta = tmp_path / "datos.json"
    repositorio = RepositorioJson(ruta)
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
    repositorio.guardar(estado)

    cargado = repositorio.cargar()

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
    repositorio = RepositorioJson(tmp_path / "datos.json")
    estado = Estado()
    fruta = Fruta.crear(nombre="Manzanas", cantidad=1)
    estado.heladera.agregar_comida(fruta)
    fecha_guardada = fruta.get_fecha_vencimiento()
    repositorio.guardar(estado)

    cargado = repositorio.cargar()
    fruta_cargada = cargado.heladera.get_comida_por_nombre("Manzanas")

    assert fruta_cargada.get_fecha_vencimiento() == fecha_guardada
    assert fruta_cargada.get_fecha_es_estimada() is True


def test_la_comida_cargada_vuelve_a_pertenecer_a_un_contenedor(tmp_path):
    repositorio = RepositorioJson(tmp_path / "datos.json")
    estado = Estado()
    estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    repositorio.guardar(estado)

    cargado = repositorio.cargar()
    bife = cargado.heladera.get_comida_por_nombre("Bife")

    with pytest.raises(ComidaEnUsoError):
        cargado.heladera.agregar_comida(bife)

    movida = cargado.heladera.mover_comida("Bife", cargado.freezer)
    assert movida is bife
    assert cargado.heladera.get_comidas() == []
    assert cargado.freezer.get_comidas() == [bife]


def test_el_json_no_guarda_el_contenedor_pero_si_los_datos_propios(tmp_path):
    ruta = tmp_path / "datos.json"
    estado = Estado()
    estado.heladera.agregar_comida(Carne.crear(nombre="Bife", cantidad=1))
    estado.freezer.agregar_comida(Pescado.crear(nombre="Merluza", cantidad=1, origen="mar"))
    RepositorioJson(ruta).guardar(estado)

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    bife = datos["heladera"][0]
    merluza = datos["freezer"][0]

    assert datos["version"] == VERSION_FORMATO
    assert bife["tipo"] == "carne"
    assert bife["cantidad"] == 1
    assert merluza["origen"] == "mar"
    assert "contenedor" not in bife
    assert "contenedor" not in merluza


def test_escritura_atomica_no_deja_archivos_temporales(tmp_path):
    ruta = tmp_path / "datos.json"
    repositorio = RepositorioJson(ruta)

    repositorio.guardar(Estado())

    assert ruta.exists()
    assert list(tmp_path.glob("*.tmp")) == []


def test_un_json_roto_se_rechaza_con_error_claro(tmp_path):
    ruta = tmp_path / "datos.json"
    ruta.write_text("{ esto no es json", encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados):
        RepositorioJson(ruta).cargar()


def test_una_version_desconocida_se_rechaza(tmp_path):
    ruta = tmp_path / "datos.json"
    datos = estado_a_datos(Estado())
    datos["version"] = VERSION_FORMATO + 1
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados, match="Versión de datos"):
        RepositorioJson(ruta).cargar()


def test_comidas_equivalentes_en_el_json_se_fusionan_al_cargar(tmp_path):
    ruta = tmp_path / "datos.json"
    datos = estado_a_datos(Estado())
    datos["freezer"] = [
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

    estado = RepositorioJson(ruta).cargar()

    comidas = estado.freezer.get_comidas()
    assert len(comidas) == 1
    assert comidas[0].get_nombre() == "Vacio"
    assert comidas[0].get_cantidad() == 3
    assert comidas[0].get_fecha_vencimiento() == date(2027, 3, 27)


def test_comidas_repetidas_con_tipos_distintos_se_rechazan(tmp_path):
    ruta = tmp_path / "datos.json"
    datos = estado_a_datos(Estado())
    datos["heladera"] = [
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
        RepositorioJson(ruta).cargar()


def test_un_campo_faltante_se_rechaza(tmp_path):
    ruta = tmp_path / "datos.json"
    datos = estado_a_datos(Estado())
    datos["heladera"] = [{"nombre": "Bife", "tipo": "carne"}]
    ruta.write_text(json.dumps(datos), encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados, match="fecha_vencimiento"):
        RepositorioJson(ruta).cargar()
