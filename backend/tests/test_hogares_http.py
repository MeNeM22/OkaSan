"""Bienvenida, elección del hogar por link o código, cookie y aislamiento."""

import pytest
from fastapi.testclient import TestClient

from app.adaptadores.identidad import (
    PARAMETRO_LINK,
    es_token_valido,
    generar_token,
    hash_token,
)
from app.controladores.sesion import NOMBRE_COOKIE
from app.domain.estado import Estado
from app.programa import crear_app_con_hogares
from tests.ayudas import cliente_web, repositorio_de


def cliente_de(tmp_path):
    return TestClient(crear_app_con_hogares(repositorio_de(tmp_path)))


def nombres_de(cliente: TestClient) -> list[str]:
    return [tarea["nombre"] for tarea in cliente.get("/tareas").json()]


def _header_con_cookie(token: str) -> dict[str, str]:
    return {"cookie": f"{NOMBRE_COOKIE}={token}"}


def _se_borra_la_cookie(respuesta) -> bool:
    return "okasan_hogar=" in respuesta.headers.get("set-cookie", "") and (
        "age=0" in respuesta.headers.get("set-cookie", "").lower()
    )


def test_la_primera_visita_muestra_la_bienvenida_sin_crear_hogar(tmp_path):
    cliente = cliente_de(tmp_path)

    respuesta = cliente.get("/web")

    assert respuesta.status_code == 200
    assert "Bienvenido" in respuesta.text
    assert "Bienvenido" in cliente.get("/").text
    assert "Crear hogar" in respuesta.text
    assert "Unirme" in respuesta.text
    assert 'href="/web/comidas"' not in respuesta.text
    assert cliente.cookies.get(NOMBRE_COOKIE) is None
    assert list(tmp_path.iterdir()) == []


def test_la_bienvenida_tiene_las_dos_opciones(tmp_path):
    cliente = cliente_de(tmp_path)

    respuesta = cliente.get("/web")

    assert 'action="/web/nuevo"' in respuesta.text
    assert 'action="/web/unirse"' in respuesta.text
    assert 'name="codigo"' in respuesta.text
    assert "Si pegás el link completo" in respuesta.text
    assert "Link de este hogar" not in respuesta.text


def test_una_pagina_privada_sin_hogar_vuelve_a_la_bienvenida(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    respuesta = cliente.get("/web/comidas")

    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/web"


def test_crear_hogar_fija_la_cookie_y_guarda_el_hogar_vacio(tmp_path):
    cliente = cliente_de(tmp_path)

    respuesta = cliente.post("/web/nuevo")

    assert respuesta.status_code == 200
    assert "Tu casa" in respuesta.text
    token = cliente.cookies.get(NOMBRE_COOKIE)
    assert es_token_valido(token)
    assert nombres_de(cliente) == []
    # Guardar el hogar vacío permite que su código se pueda usar para unirse.
    assert (tmp_path / f"{hash_token(token)}.json").exists()


def test_la_api_sin_hogar_responde_401_y_no_crea_nada(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    lectura = cliente.get("/tareas")
    alta = cliente.post("/tareas", json={"nombre": "Barrer"})
    estado = cliente.get("/estado")

    assert lectura.status_code == 401
    assert alta.status_code == 401
    assert estado.status_code == 401
    assert "Falta el hogar" in lectura.json()["detail"]
    assert cliente.cookies.get(NOMBRE_COOKIE) is None
    assert list(tmp_path.iterdir()) == []


def test_la_voz_sin_hogar_responde_401_y_no_crea_nada(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    respuesta = cliente.post(
        "/voz/interpretar", json={"texto": "agregá dos yogures a la heladera"}
    )

    assert respuesta.status_code == 401
    assert cliente.cookies.get(NOMBRE_COOKIE) is None
    assert list(tmp_path.iterdir()) == []


def test_la_api_con_un_token_que_no_existe_responde_404(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )
    token = generar_token()

    tareas = cliente.get(f"/tareas?{PARAMETRO_LINK}={token}")
    alta = cliente.post(
        f"/tareas?{PARAMETRO_LINK}={token}", json={"nombre": "Barrer"}
    )
    voz = cliente.post(
        f"/voz/interpretar?{PARAMETRO_LINK}={token}",
        json={"texto": "agregá dos yogures a la heladera"},
    )

    assert tareas.status_code == 404
    assert alta.status_code == 404
    assert voz.status_code == 404
    assert cliente.cookies.get(NOMBRE_COOKIE) is None
    assert list(tmp_path.iterdir()) == []


def test_la_web_con_un_link_que_no_existe_da_404_con_la_pagina_de_link_invalido(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )
    token = generar_token()

    respuesta = cliente.get(f"/web?{PARAMETRO_LINK}={token}")
    privada = cliente.get(f"/web/comidas?{PARAMETRO_LINK}={token}")

    assert respuesta.status_code == 404
    assert "text/html" in respuesta.headers["content-type"]
    assert "Este link no abre ningún hogar" in respuesta.text
    assert "No encontramos un hogar" in respuesta.text
    assert privada.status_code == 404
    assert "Este link no abre ningún hogar" in privada.text
    assert cliente.cookies.get(NOMBRE_COOKIE) is None
    assert list(tmp_path.iterdir()) == []


def test_la_voz_con_un_hogar_existente_ya_funciona(tmp_path):
    cliente = cliente_de(tmp_path)
    cliente.post("/web/nuevo")

    respuesta = cliente.post(
        "/voz/interpretar", json={"texto": "agregá dos yogures a la heladera"}
    )

    assert respuesta.status_code == 200
    assert "propuestas" in respuesta.json()


def test_una_cookie_inexistente_se_borra_y_muestra_la_bienvenida(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )
    token_viejo = generar_token()

    respuesta = cliente.get("/web", headers=_header_con_cookie(token_viejo))

    assert respuesta.status_code == 200
    assert "Bienvenido" in respuesta.text
    assert _se_borra_la_cookie(respuesta)
    assert list(tmp_path.iterdir()) == []


def test_una_cookie_inexistente_en_una_pagina_privada_vuelve_a_la_bienvenida(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    respuesta = cliente.get(
        "/web/comidas", headers=_header_con_cookie(generar_token())
    )

    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/web"
    assert _se_borra_la_cookie(respuesta)
    assert list(tmp_path.iterdir()) == []


def test_la_api_con_una_cookie_inexistente_responde_404_y_la_borra(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    respuesta = cliente.get(
        "/tareas", headers=_header_con_cookie(generar_token())
    )

    assert respuesta.status_code == 404
    assert _se_borra_la_cookie(respuesta)
    assert list(tmp_path.iterdir()) == []


def test_las_paginas_publicas_andan_aunque_la_cookie_sea_vieja(tmp_path):
    repositorio = repositorio_de(tmp_path)
    cliente = TestClient(crear_app_con_hogares(repositorio), follow_redirects=False)
    cookie_vieja = _header_con_cookie(generar_token())

    bienvenida = cliente.get("/web", headers=cookie_vieja)
    nuevo = cliente.get("/web/nuevo", headers=cookie_vieja)

    assert bienvenida.status_code == 200
    assert "Bienvenido" in bienvenida.text
    assert nuevo.status_code == 200
    assert "¿Cuántos equipos" in nuevo.text

    otro = TestClient(crear_app_con_hogares(repositorio))
    otro.post("/web/nuevo")
    otro.post("/tareas", json={"nombre": "Barrer"})
    token = otro.cookies.get(NOMBRE_COOKIE)

    unirse = cliente.post(
        "/web/unirse", data={"codigo": token}, headers=cookie_vieja
    )

    assert unirse.status_code == 303
    assert unirse.headers["location"] == "/web"
    assert cliente.cookies.get(NOMBRE_COOKIE) == token

    creado = cliente.post("/web/nuevo", headers=cookie_vieja)
    assert creado.status_code == 303
    assert es_token_valido(cliente.cookies.get(NOMBRE_COOKIE))


def test_las_rutas_publicas_siguen_abiertas_sin_hogar(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    for ruta in ("/health", "/docs", "/redoc", "/openapi.json", "/web/estatico/estilos.css"):
        assert cliente.get(ruta).status_code == 200, ruta

    assert list(tmp_path.iterdir()) == []


def test_unirse_con_el_codigo_abre_el_hogar_compartido(tmp_path):
    repositorio = repositorio_de(tmp_path)
    primero = TestClient(crear_app_con_hogares(repositorio))
    primero.post("/web/nuevo")
    primero.post("/tareas", json={"nombre": "Barrer"})
    token = primero.cookies.get(NOMBRE_COOKIE)

    segundo = TestClient(crear_app_con_hogares(repositorio), follow_redirects=False)
    respuesta = segundo.post("/web/unirse", data={"codigo": token})

    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/web"
    assert segundo.cookies.get(NOMBRE_COOKIE) == token
    assert nombres_de(segundo) == ["Barrer"]


def test_unirse_acepta_el_link_completo(tmp_path):
    repositorio = repositorio_de(tmp_path)
    primero = TestClient(crear_app_con_hogares(repositorio))
    primero.post("/web/nuevo")
    token = primero.cookies.get(NOMBRE_COOKIE)

    segundo = TestClient(crear_app_con_hogares(repositorio), follow_redirects=False)
    respuesta = segundo.post(
        "/web/unirse",
        data={"codigo": f"https://okasan.onrender.com/web?hogar={token}"},
    )

    assert respuesta.status_code == 303
    assert segundo.cookies.get(NOMBRE_COOKIE) == token


@pytest.mark.parametrize(
    "codigo",
    ["", "malo", "https://okasan.onrender.com/web?hogar=malo"],
)
def test_unirse_con_un_codigo_invalido_muestra_el_error(tmp_path, codigo):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    respuesta = cliente.post("/web/unirse", data={"codigo": codigo})

    assert respuesta.status_code == 400
    assert "No reconozco ese código" in respuesta.text
    assert cliente.cookies.get(NOMBRE_COOKIE) is None
    assert list(tmp_path.iterdir()) == []


def test_unirse_con_un_codigo_valido_que_no_existe_muestra_el_error(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    respuesta = cliente.post("/web/unirse", data={"codigo": generar_token()})

    assert respuesta.status_code == 400
    assert "No encontramos un hogar" in respuesta.text
    assert cliente.cookies.get(NOMBRE_COOKIE) is None
    assert list(tmp_path.iterdir()) == []


def test_el_link_compartido_abre_el_mismo_hogar_en_otro_navegador(tmp_path):
    repositorio = repositorio_de(tmp_path)
    primero = TestClient(crear_app_con_hogares(repositorio))
    primero.post("/web/nuevo")
    primero.post("/tareas", json={"nombre": "Barrer"})
    token = primero.cookies.get(NOMBRE_COOKIE)

    segundo = TestClient(crear_app_con_hogares(repositorio), follow_redirects=False)
    entrada = segundo.get(f"/web?{PARAMETRO_LINK}={token}")

    assert entrada.status_code == 303
    assert entrada.headers["location"] == "/web"
    assert segundo.cookies.get(NOMBRE_COOKIE) == token
    assert nombres_de(segundo) == ["Barrer"]


def test_dos_hogares_distintos_no_comparten_tareas(tmp_path):
    repositorio = repositorio_de(tmp_path)
    primero = TestClient(crear_app_con_hogares(repositorio))
    segundo = TestClient(crear_app_con_hogares(repositorio))
    primero.post("/web/nuevo")
    segundo.post("/web/nuevo")
    primero.post("/tareas", json={"nombre": "Solo uno"})
    segundo.post("/tareas", json={"nombre": "Solo dos"})

    assert nombres_de(primero) == ["Solo uno"]
    assert nombres_de(segundo) == ["Solo dos"]


def test_un_link_invalido_da_error_y_no_crea_hogar(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    respuesta = cliente.get(f"/tareas?{PARAMETRO_LINK}=malo")

    assert respuesta.status_code == 400
    assert "no es válido" in respuesta.json()["detail"]
    assert cliente.cookies.get(NOMBRE_COOKIE) is None
    assert list(tmp_path.iterdir()) == []


def test_el_link_gana_sobre_la_cookie_que_ya_tenia_el_navegador(tmp_path):
    repositorio = repositorio_de(tmp_path)
    cliente = TestClient(crear_app_con_hogares(repositorio), follow_redirects=False)
    cliente.post("/web/nuevo")
    cliente.post("/tareas", json={"nombre": "Hogar viejo"})
    otro = TestClient(crear_app_con_hogares(repositorio), follow_redirects=False)
    otro.post("/web/nuevo")
    token_nuevo = otro.cookies.get(NOMBRE_COOKIE)

    cliente.get(f"/web?{PARAMETRO_LINK}={token_nuevo}")

    assert cliente.cookies.get(NOMBRE_COOKIE) == token_nuevo
    assert nombres_de(cliente) == []


def test_la_api_tambien_acepta_el_hogar_por_link(tmp_path):
    repositorio = repositorio_de(tmp_path)
    primero = TestClient(crear_app_con_hogares(repositorio))
    primero.post("/web/nuevo")
    token = primero.cookies.get(NOMBRE_COOKIE)
    cliente = TestClient(crear_app_con_hogares(repositorio))
    cliente.post(f"/tareas?{PARAMETRO_LINK}={token}", json={"nombre": "Del link"})

    otro = TestClient(crear_app_con_hogares(repositorio))
    assert otro.get("/tareas").status_code == 401
    assert [
        tarea["nombre"]
        for tarea in otro.get(f"/tareas?{PARAMETRO_LINK}={token}").json()
    ] == ["Del link"]


def test_una_request_lee_el_estado_una_sola_vez(tmp_path):
    class RepositorioConConteo:
        def __init__(self) -> None:
            self.interno = repositorio_de(tmp_path)
            self.lecturas = 0

        def cargar(self, hogar_id: str) -> tuple[Estado, int] | None:
            self.lecturas += 1
            return self.interno.cargar(hogar_id)

        def guardar(self, estado: Estado, hogar_id: str, version_esperada: int) -> int:
            return self.interno.guardar(estado, hogar_id, version_esperada)

    repositorio = RepositorioConConteo()
    cliente = TestClient(crear_app_con_hogares(repositorio))
    cliente.post("/web/nuevo")
    repositorio.lecturas = 0

    cliente.get("/web/comidas")

    assert repositorio.lecturas == 1


def test_el_inicio_muestra_el_link_para_compartir(tmp_path):
    cliente = cliente_de(tmp_path)
    cliente.post("/web/nuevo")

    respuesta = cliente.get("/web")
    token = cliente.cookies.get(NOMBRE_COOKIE)

    assert f"/web?{PARAMETRO_LINK}={token}" in respuesta.text
    assert "Crear otro hogar" in respuesta.text
    assert "Copiar link" in respuesta.text


def test_crear_otro_hogar_deja_el_anterior_intacto(tmp_path):
    repositorio = repositorio_de(tmp_path)
    primero = TestClient(
        crear_app_con_hogares(repositorio), follow_redirects=False
    )
    primero.post("/web/nuevo")
    primero.post("/tareas", json={"nombre": "Tarea vieja"})
    token_viejo = primero.cookies.get(NOMBRE_COOKIE)

    pregunta = primero.get("/web/nuevo")
    assert pregunta.status_code == 200
    assert "¿Cuántos equipos" in pregunta.text

    respuesta = primero.post("/web/nuevo")

    assert respuesta.status_code == 303
    assert respuesta.headers["location"] == "/web"
    token_nuevo = primero.cookies.get(NOMBRE_COOKIE)
    assert token_nuevo != token_viejo
    assert nombres_de(primero) == []

    vuelta = TestClient(crear_app_con_hogares(repositorio), follow_redirects=False)
    vuelta.get(f"/web?{PARAMETRO_LINK}={token_viejo}")
    assert nombres_de(vuelta) == ["Tarea vieja"]


def test_crear_hogar_pregunta_cuantos_equipos_y_guarda_sus_compartimientos(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    formulario = cliente.get("/web/nuevo", params={"equipos": "2"})
    assert formulario.status_code == 200
    assert "llaman?" in formulario.text
    assert 'name="nombre_1"' in formulario.text
    assert 'value="Heladera 2"' in formulario.text

    respuesta = cliente.post(
        "/web/nuevo",
        data={
            "equipos": "2",
            "nombre_0": "Heladera cocina",
            "compartimiento_0": "ambos",
            "nombre_1": "Freezer garage",
            "compartimiento_1": "freezer",
        },
    )

    assert respuesta.status_code == 303
    pagina = cliente.get("/web/aparatos").text
    assert "Heladera cocina" in pagina
    assert "Freezer garage" in pagina
    assert "Frío y freezer" in pagina
    assert "Solo freezer" in pagina
    opciones = cliente.get("/web/comidas/nueva").text
    assert "Heladera cocina · Frío" in opciones
    assert "Freezer garage · Freezer" in opciones
    assert "Freezer garage · Frío" not in opciones


def test_crear_hogar_con_dos_equipos_iguales_muestra_error(tmp_path):
    cliente = TestClient(
        crear_app_con_hogares(repositorio_de(tmp_path)), follow_redirects=False
    )

    respuesta = cliente.post(
        "/web/nuevo",
        data={
            "equipos": "2",
            "nombre_0": "Heladera",
            "nombre_1": "heladera",
        },
    )

    assert respuesta.status_code == 400
    assert "mismo nombre" in respuesta.text


def test_un_link_invalido_muestra_una_pagina_para_crear_otro(tmp_path):
    cliente = TestClient(crear_app_con_hogares(repositorio_de(tmp_path)))

    respuesta = cliente.get(f"/web?{PARAMETRO_LINK}=malo")

    assert respuesta.status_code == 400
    assert "text/html" in respuesta.headers["content-type"]
    assert "Este link no abre ningún hogar" in respuesta.text
    assert "/web/nuevo" in respuesta.text


def test_el_modo_con_hogar_fijo_no_muestra_el_banner(tmp_path):
    respuesta = cliente_web(repositorio_de(tmp_path)).get("/web")

    assert "Link de este hogar" not in respuesta.text
