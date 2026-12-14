"""Tests del endpoint de voz: interpreta y devuelve propuestas sin guardar."""

from app.controladores.api import voz as adaptador_voz
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida
from app.voz.modelos import Accion, Propuesta
from tests.ayudas import cliente_api, repositorio_de


def test_interpretar_devuelve_la_propuesta_de_una_comida(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "agregá dos yogures a la heladera", "hoy": "2026-12-08"},
    )

    assert respuesta.status_code == 200
    propuesta = respuesta.json()["propuestas"][0]
    assert propuesta["accion"] == "agregar_comida"
    assert propuesta["nombre"] == "Yogures"
    assert propuesta["cantidad"] == 2
    assert propuesta["medio"] == "refrigerada"
    assert propuesta["tipo"] == "lacteo"


def test_interpretar_devuelve_la_propuesta_de_una_tarea(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "limpiar el baño el viernes", "hoy": "2026-12-08"},
    )

    propuesta = respuesta.json()["propuestas"][0]
    assert propuesta["accion"] == "agregar_tarea"
    assert propuesta["nombre"] == "Limpiar el baño"
    assert propuesta["fecha_limite"] == "2026-12-11"
    assert propuesta["responsable"] is None


def test_interpretar_respeta_la_fecha_que_manda_el_cliente(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "lavar los platos mañana", "hoy": "2026-12-08"},
    )

    assert respuesta.json()["hoy"] == "2026-12-08"
    assert respuesta.json()["propuestas"][0]["fecha_limite"] == "2026-12-09"


def test_interpretar_no_guarda_nada(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))

    cliente.post(
        "/voz/interpretar",
        json={"texto": "agregá dos yogures a la heladera", "hoy": "2026-12-08"},
    )

    assert cliente.get("/estado").json()["heladera"] == []
    assert cliente.get("/estado").json()["tareas"] == []


def test_interpretar_avisa_cuando_no_entiende(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "hola, ¿cómo andás?", "hoy": "2026-12-08"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["propuestas"] == []
    assert respuesta.json()["detalle"]


def test_interpretar_exige_un_texto(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar", json={"texto": ""}
    )

    assert respuesta.status_code == 422


def test_la_propuesta_de_mover_incluye_origen_y_destino(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "pasá la leche al freezer", "hoy": "2026-12-08"},
    )

    propuesta = respuesta.json()["propuestas"][0]
    assert propuesta["accion"] == "mover_comida"
    assert propuesta["desde"] == "refrigerada"
    assert propuesta["hacia"] == "congelada"


def test_el_endpoint_usa_el_modelo_cuando_responde(tmp_path, monkeypatch):
    propuesta = Propuesta(
        accion=Accion.AGREGAR_COMIDA,
        nombre="Leche",
        cantidad=1,
        medio=MedioConservacion.REFRIGERADA,
        tipo=TipoComida.LACTEO,
    )
    monkeypatch.setattr(
        adaptador_voz, "interpretar_dictado", lambda texto, *, hoy: ([propuesta], None)
    )

    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "guardá lo que sobró del pollo", "hoy": "2026-12-08"},
    )

    assert respuesta.json()["motor"] == "ia"
    assert respuesta.json()["propuestas"][0]["nombre"] == "Leche"


def test_el_endpoint_vuelve_a_las_reglas_si_el_modelo_falla(tmp_path, monkeypatch):
    monkeypatch.setattr(
        adaptador_voz, "interpretar_dictado", lambda texto, *, hoy: (None, "error")
    )

    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "agregá dos yogures a la heladera", "hoy": "2026-12-08"},
    )

    cuerpo = respuesta.json()
    assert cuerpo["motor"] == "reglas"
    assert cuerpo["aviso"] is None
    assert cuerpo["propuestas"][0]["nombre"] == "Yogures"


def test_el_endpoint_avisa_cuando_el_modelo_se_quedó_sin_cupo(tmp_path, monkeypatch):
    monkeypatch.setattr(
        adaptador_voz, "interpretar_dictado", lambda texto, *, hoy: (None, "cuota")
    )

    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "agregá dos yogures a la heladera", "hoy": "2026-12-08"},
    )

    cuerpo = respuesta.json()
    assert cuerpo["motor"] == "reglas"
    assert "límite de uso" in cuerpo["aviso"]
    assert cuerpo["propuestas"][0]["nombre"] == "Yogures"


def test_sin_clave_el_endpoint_no_llama_al_modelo(tmp_path, monkeypatch):
    monkeypatch.delenv("VOZ_IA_CLAVE", raising=False)

    def no_llamar(*_args):
        raise AssertionError("no se debía llamar al modelo")

    monkeypatch.setattr("app.voz.ia._pedir", no_llamar)

    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/voz/interpretar",
        json={"texto": "agregá dos yogures a la heladera", "hoy": "2026-12-08"},
    )

    assert respuesta.json()["motor"] == "reglas"
