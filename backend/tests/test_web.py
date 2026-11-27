"""Tests de las páginas HTML: formularios, renderizado y uso del servicio."""

from fastapi.testclient import TestClient

from app.adaptadores.http import crear_app
from app.infraestructura.repositorio_json import RepositorioJson
from app.servicio_hogar import ServicioHogar


def _client(tmp_path) -> TestClient:
    app = crear_app(ServicioHogar(RepositorioJson(tmp_path / "datos.json")))
    return TestClient(app, follow_redirects=False)


def _comida(nombre: str = "Bife", medio: str = "refrigerada") -> dict[str, str]:
    return {
        "nombre": nombre,
        "cantidad": "2",
        "tipo": "carne",
        "medio": medio,
    }


def test_inicio_y_navegacion(tmp_path):
    cliente = _client(tmp_path)

    assert cliente.get("/").status_code == 200
    pagina = cliente.get("/web")
    assert pagina.status_code == 200
    assert 'href="/web/comidas"' in pagina.text
    assert 'href="/web/tareas"' in pagina.text


def test_layout_carga_el_script_de_formularios(tmp_path):
    cliente = _client(tmp_path)

    pagina = cliente.get("/web")
    assert "/web/estatico/formularios.js" in pagina.text
    assert cliente.get("/web/estatico/formularios.js").status_code == 200


def test_agregar_comida_por_formulario_se_ve_en_la_web_y_en_la_api(tmp_path):
    cliente = _client(tmp_path)

    respuesta = cliente.post("/web/comidas/nueva", data=_comida())

    assert respuesta.status_code == 303
    pagina = cliente.get("/web/comidas")
    assert "Bife" in pagina.text
    assert "Carne" in pagina.text
    assert "estimada" in pagina.text
    assert [c["nombre"] for c in cliente.get("/comidas", params={"medio": "refrigerada"}).json()] == [
        "Bife"
    ]


def test_formulario_con_fecha_invalida_muestra_error_y_no_guarda(tmp_path):
    cliente = _client(tmp_path)
    datos = _comida()
    datos["fecha_vencimiento"] = "no-es-una-fecha"

    respuesta = cliente.post("/web/comidas/nueva", data=datos)

    assert respuesta.status_code == 400
    assert "AAAA-MM-DD" in respuesta.text
    assert cliente.get("/estado").json()["heladera"] == []


def test_mover_y_quitar_comida_por_formulario(tmp_path):
    cliente = _client(tmp_path)
    cliente.post("/web/comidas/nueva", data=_comida())

    movida = cliente.post(
        "/web/comidas/mover",
        data={"nombre": "Bife", "desde": "refrigerada", "hacia": "congelada"},
    )

    assert movida.status_code == 303
    assert cliente.get("/comidas", params={"medio": "refrigerada"}).json() == []
    pagina = cliente.get("/web/comidas")
    assert "Freezer" in pagina.text
    assert "Mover a Heladera" in pagina.text

    quitada = cliente.post(
        "/web/comidas/quitar",
        data={"nombre": "bife", "medio": "congelada"},
    )

    assert quitada.status_code == 303
    assert cliente.get("/estado").json()["freezer"] == []


def test_tareas_por_formulario(tmp_path):
    cliente = _client(tmp_path)
    datos = {
        "nombre": "Sacar la basura",
        "responsable": "Ana",
        "fecha_limite": "2026-12-01",
    }

    assert cliente.post("/web/tareas/nueva", data=datos).status_code == 303
    pagina = cliente.get("/web/tareas")
    assert "Sacar la basura" in pagina.text
    assert "Ana" in pagina.text
    assert "2026-12-01" in pagina.text

    assert (
        cliente.post(
            "/web/tareas/estado",
            data={"nombre": "sacar la basura", "estado": "hecha"},
        ).status_code
        == 303
    )
    assert "Hecha" in cliente.get("/web/tareas").text

    assert (
        cliente.post(
            "/web/tareas/responsable",
            data={"nombre": "Sacar la basura", "responsable": ""},
        ).status_code
        == 303
    )
    tareas = cliente.get("/tareas").json()
    assert tareas[0]["responsable"] is None
    assert tareas[0]["estado"] == "hecha"

    assert (
        cliente.post("/web/tareas/quitar", data={"nombre": "Sacar la basura"}).status_code
        == 303
    )
    assert cliente.get("/tareas").json() == []


def test_estado_de_tarea_invalido_muestra_error(tmp_path):
    cliente = _client(tmp_path)
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar"})

    respuesta = cliente.post(
        "/web/tareas/estado",
        data={"nombre": "Lavar", "estado": "desconocido"},
    )

    assert respuesta.status_code == 400
    assert "Estado de tarea desconocido" in respuesta.text
