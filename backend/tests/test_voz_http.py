"""Tests del endpoint de voz: interpreta y devuelve propuestas sin guardar."""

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
