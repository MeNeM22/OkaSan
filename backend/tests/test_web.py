"""Tests de las páginas HTML: formularios, renderizado y uso del servicio."""

import re
from datetime import timedelta

from fastapi.testclient import TestClient

from app.controladores.web.comun import RUTA_PLANTILLAS
from app.controladores.web.fechas_texto import fecha_limite_legible
from app.domain.aparato import Aparato
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.fechas import hoy
from app.programa import crear_app
from app.sistemas import SistemaHogar
from tests.ayudas import (
    HOGAR_TEST,
    ORDEN_POR_VENCIMIENTO,
    cliente_web,
    fechas_de_vencimiento,
    repositorio_de,
)


def _comida(nombre: str = "Bife", medio: str = "refrigerada") -> dict[str, str]:
    return {
        "nombre": nombre,
        "cantidad": "2",
        "tipo": "carne",
        "medio": medio,
    }


def test_inicio_y_navegacion(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    assert cliente.get("/").status_code == 200
    pagina = cliente.get("/web")
    assert pagina.status_code == 200
    assert 'href="/web/comidas"' in pagina.text
    assert 'href="/web/tareas"' in pagina.text


def test_el_layout_no_intercepta_enter_en_los_formularios(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    pagina = cliente.get("/web")
    assert "/web/estatico/formularios.js" not in pagina.text
    assert cliente.get("/web/estatico/formularios.js").status_code == 404


def test_layout_ofrece_boton_de_tema(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    pagina = cliente.get("/web").text

    assert "/web/estatico/tema.js" in pagina
    assert pagina.index("tema.js") < pagina.index("estilos.css")
    assert 'id="boton-tema"' in pagina
    assert 'aria-pressed="false"' in pagina
    assert cliente.get("/web/estatico/tema.js").status_code == 200


def test_los_estilos_definen_ambos_temas(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    estilos = cliente.get("/web/estatico/estilos.css").text

    assert ':root[data-tema="oscuro"]' in estilos
    assert "color-scheme: dark" in estilos
    assert "--fondo: #171512" in estilos


def test_inicio_muestra_resumen_y_navegacion_activa(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/comidas/nueva", data=_comida())
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar"})

    inicio = cliente.get("/web")
    assert 'data-valor="1"' in inicio.text
    assert "Todo al día" in inicio.text
    assert 'class="enlace activo" href="/web/comidas"' in cliente.get("/web/comidas").text


def test_el_inicio_muestra_lo_que_vence_primero(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    comida = _comida("Yogur")
    comida["fecha_vencimiento"] = (hoy() + timedelta(days=2)).isoformat()
    assert cliente.post("/web/comidas/nueva", data=comida).status_code == 303
    assert cliente.post(
        "/web/tareas/nueva",
        data={"nombre": "Lavar", "fecha_limite": (hoy() + timedelta(days=5)).isoformat()},
    ).status_code == 303

    inicio = cliente.get("/web").text

    assert 'class="tarjeta-flotante tarjeta-flotante--heladera"' in inicio
    assert 'class="tarjeta-flotante tarjeta-flotante--tareas"' in inicio
    assert 'href="/web/comidas"' in inicio
    assert 'href="/web/tareas"' in inicio
    assert "Vence en 2 días" in inicio
    # La comida vence antes que la tarea, así que va primero.
    assert inicio.index("Yogur") < inicio.index("Lavar")


def test_las_burbujas_son_enlaces_y_la_copia_no_se_enfoca(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    comida = _comida("Yogur")
    comida["fecha_vencimiento"] = (hoy() + timedelta(days=2)).isoformat()
    assert cliente.post("/web/comidas/nueva", data=comida).status_code == 303
    assert cliente.post(
        "/web/tareas/nueva",
        data={"nombre": "Lavar", "fecha_limite": (hoy() + timedelta(days=5)).isoformat()},
    ).status_code == 303

    inicio = cliente.get("/web").text
    estilos = cliente.get("/web/estatico/estilos.css").text

    assert '<nav class="burbujas" aria-label="Próximos vencimientos">' in inicio
    assert inicio.count('class="burbujas__vuelta') == 2
    # La copia que repite la lista queda fuera del orden del teclado.
    copia = inicio.split('class="burbujas__vuelta burbujas__copia"', 1)[1].split("</div>", 1)[0]
    assert copia.count('tabindex="-1"') == 2
    original = inicio.split('class="burbujas__vuelta"', 1)[1].split("</div>", 1)[0]
    assert "tabindex" not in original
    # Al pasar el mouse o al entrar con el teclado, la columna se pausa.
    assert ".burbujas:hover .burbujas__viaje" in estilos
    assert ".burbujas:focus-within .burbujas__viaje" in estilos
    assert "animation-play-state: paused" in estilos
    # La comida lleva a su heladera y compartimiento; la tarea, al tablero.
    destino = re.search(
        r'href="(/web/comidas\?aparato=[A-Za-z0-9_-]+#lugar-[A-Za-z0-9_-]+-refrigerada)"',
        original,
    )
    assert destino is not None
    assert 'href="/web/tareas"' in original
    assert cliente.get(destino.group(1).split("#", 1)[0]).status_code == 200


def test_sin_vencimientos_las_burbujas_llevan_a_las_secciones(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    # Una tarea sin fecha no aparece en las burbujas, pero el hogar no está vacío.
    assert cliente.post("/web/tareas/nueva", data={"nombre": "Pasear al perro"}).status_code == 303

    inicio = cliente.get("/web").text

    assert 'class="burbujas burbujas--quietas"' in inicio
    assert 'class="tarjeta-flotante tarjeta-flotante--heladera" href="/web/comidas"' in inicio
    assert 'class="tarjeta-flotante tarjeta-flotante--tareas" href="/web/tareas"' in inicio


def test_la_lista_de_comidas_no_repite_la_fecha_exacta(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    fecha = hoy() + timedelta(days=2)
    comida = _comida("Yogur")
    comida["fecha_vencimiento"] = fecha.isoformat()
    assert cliente.post("/web/comidas/nueva", data=comida).status_code == 303

    texto = cliente.get("/web/comidas").text

    assert fecha.isoformat() not in texto
    assert "Vence en 2 días" in texto


def test_el_inicio_avisa_comida_vencida_en_la_heladera(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    datos = _comida("Yogur")
    datos["fecha_vencimiento"] = (hoy() - timedelta(days=1)).isoformat()
    assert cliente.post("/web/comidas/nueva", data=datos).status_code == 303

    inicio = cliente.get("/web").text

    assert "Todo al día" not in inicio
    assert '<a class="pill__aviso" href="/web/comidas">1 comida vencida</a>' in inicio
    assert 'data-valor="1"' in inicio


def test_el_inicio_cuenta_la_comida_vencida_del_freezer_de_otro_equipo(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    garage = servicio.get_estado().get_aparatos()[1]
    datos = _comida("Helado", medio="congelada")
    datos["fecha_vencimiento"] = (hoy() - timedelta(days=2)).isoformat()
    datos["lugar"] = f"{garage.get_id()}:congelada"
    assert cliente.post("/web/comidas/nueva", data=datos).status_code == 303

    inicio = cliente.get("/web").text

    assert "Todo al día" not in inicio
    assert "1 comida vencida" in inicio


def test_una_comida_que_vence_hoy_no_cuenta_como_vencida(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    datos = _comida("Yogur")
    datos["fecha_vencimiento"] = hoy().isoformat()
    assert cliente.post("/web/comidas/nueva", data=datos).status_code == 303

    inicio = cliente.get("/web").text

    assert "Todo al día" in inicio
    assert "comida vencida" not in inicio


def test_sin_nada_vencido_el_inicio_sigue_al_dia(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    datos = _comida("Yogur")
    datos["fecha_vencimiento"] = (hoy() + timedelta(days=3)).isoformat()
    cliente.post("/web/comidas/nueva", data=datos)
    cliente.post(
        "/web/tareas/nueva",
        data={"nombre": "Lavar", "fecha_limite": (hoy() + timedelta(days=2)).isoformat()},
    )

    inicio = cliente.get("/web").text

    assert "Todo al día" in inicio


def test_el_inicio_dice_cuantas_comidas_y_tareas_vencieron(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    datos = _comida("Yogur")
    datos["fecha_vencimiento"] = (hoy() - timedelta(days=1)).isoformat()
    cliente.post("/web/comidas/nueva", data=datos)
    for nombre in ("Lavar", "Barrer"):
        cliente.post(
            "/web/tareas/nueva",
            data={"nombre": nombre, "fecha_limite": (hoy() - timedelta(days=1)).isoformat()},
        )

    inicio = cliente.get("/web").text
    texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", inicio))

    assert 'href="/web/comidas">1 comida</a>' in inicio
    assert 'href="/web/tareas">2 tareas vencidas</a>' in inicio
    assert "1 comida y 2 tareas vencidas" in texto


def test_el_inicio_vacio_guias_los_primeros_pasos(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    inicio = cliente.get("/web").text

    assert "Empezá por acá" in inicio
    assert 'href="/web/comidas/nueva"' in inicio
    assert 'href="/web/tareas/nueva"' in inicio
    assert "data-abrir-compartir" in inicio
    assert 'class="metricas' not in inicio
    assert "Próximos vencimientos" not in inicio

    cliente.post("/web/comidas/nueva", data=_comida())
    con_comida = cliente.get("/web").text
    assert "Empezá por acá" not in con_comida
    assert "Próximos vencimientos" in con_comida


def test_el_inicio_resume_en_tres_tarjetas_y_sin_repetir_vencidas(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    datos = _comida("Yogur")
    datos["fecha_vencimiento"] = (hoy() - timedelta(days=1)).isoformat()
    cliente.post("/web/comidas/nueva", data=datos)

    inicio = cliente.get("/web").text

    assert "En la heladera" in inicio
    assert "En el freezer" in inicio
    assert "Tareas pendientes" in inicio
    assert "Comidas en frío" not in inicio
    assert "Comidas vencidas" not in inicio
    assert "Tareas vencidas" not in inicio
    assert inicio.count('class="metrica ') == 3


def test_la_barra_dice_heladeras_y_comparte_la_heladera(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    inicio = cliente.get("/web").text

    assert 'href="/web/aparatos">Heladeras</a>' in inicio
    assert ">Equipos</a>" not in inicio
    # El panel de compartir solo se muestra cuando hay link del hogar; el texto
    # vive en la plantilla y tiene que decir «heladera» como el resto.
    plantilla = (RUTA_PLANTILLAS / "layout.html").read_text(encoding="utf-8")
    assert "esta misma heladera" in plantilla
    assert "nevera" not in plantilla


def test_estilos_y_efectos_se_sirven(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    assert cliente.get("/web/estatico/estilos.css").status_code == 200
    assert cliente.get("/web/estatico/efectos.js").status_code == 200


def test_las_areas_se_deslizan_de_costado(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    inicio = cliente.get("/web").text
    estilos = cliente.get("/web/estatico/estilos.css").text
    javascript = cliente.get("/web/estatico/efectos.js").text
    tema = cliente.get("/web/estatico/tema.js").text

    assert '<body data-area="inicio">' in inicio
    assert '"/web/comidas": "comidas"' in javascript
    assert '"/web/tareas": "tareas"' in javascript
    assert 'html[data-desliz="adelante"]::view-transition-new(root)' in estilos
    assert 'html[data-desliz="atras"]::view-transition-old(root)' in estilos
    assert "area-entra-derecha" in estilos
    assert "area-sale-izquierda" in estilos
    assert "area-entra-izquierda" in estilos
    assert "okasan-desliz" in tema
    assert "sessionStorage.setItem" in javascript
    # Firefox no anima el cambio entre documentos: el respaldo va por CSS.
    assert "onpagereveal" in tema
    assert "sinTransicion" in tema
    assert 'html[data-sin-transicion][data-desliz="adelante"] .principal' in estilos
    assert "area-sale-suave-izquierda" in javascript
    assert "area-sale-suave-izquierda" in estilos
    assert "pageshow" in javascript
    # El sentido lo aplica también la página que sale: cada lado se anima con
    # el CSS de su propio documento, y si el que sale no lo sabe usa el fundido
    # por defecto. Se veía como dos animaciones encimadas y como una carga.
    assert "document.documentElement.dataset.desliz = direccion" in javascript
    # La barra marca el área destino en el acto, mientras viaja la página.
    assert "marcarEnlaceActivo(ruta)" in javascript
    # Llegando desde otra área los números ya están en su valor: un contador
    # subiendo durante el deslizamiento parece una sección que todavía carga.
    assert "if (reduceMotion || document.documentElement.dataset.desliz)" in javascript


def test_la_bienvenida_tiene_estilos_y_extrae_el_codigo(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    estilos = cliente.get("/web/estatico/estilos.css").text
    javascript = cliente.get("/web/estatico/efectos.js").text

    assert ".acceso__tarjeta" in estilos
    assert ".acceso__opcion" in estilos
    assert 'getAttribute("action") === "/web/unirse"' in javascript
    assert "hogar=" in javascript


def test_agregar_comida_por_formulario_se_ve_en_la_web_y_en_la_api(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    respuesta = cliente.post("/web/comidas/nueva", data=_comida())

    assert respuesta.status_code == 303
    pagina = cliente.get("/web/comidas", params={"medio": "refrigerada"})
    assert "Bife" in pagina.text
    assert "Carne" in pagina.text
    assert "estimada" in pagina.text
    assert [c["nombre"] for c in cliente.get("/comidas", params={"medio": "refrigerada"}).json()] == [
        "Bife"
    ]


def test_agregar_comida_con_espacios_intermedios_suma_la_cantidad(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    cliente.post("/web/comidas/nueva", data=_comida("Vacio", medio="congelada"))
    cliente.post("/web/comidas/nueva", data=_comida("Va cio", medio="congelada"))

    comidas = cliente.get("/comidas", params={"medio": "congelada"}).json()
    assert len(comidas) == 1
    assert comidas[0]["nombre"] == "Vacio"
    assert comidas[0]["cantidad"] == 4


def test_el_formulario_conserva_los_tipos_pasta_y_lacteo(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    for nombre, tipo in (("Fideos", "pasta"), ("Leche", "lacteo")):
        datos = _comida(nombre)
        datos["tipo"] = tipo
        assert cliente.post("/web/comidas/nueva", data=datos).status_code == 303

    comidas = cliente.get("/comidas", params={"medio": "refrigerada"}).json()
    assert {comida["nombre"]: comida["tipo"] for comida in comidas} == {
        "Fideos": "pasta",
        "Leche": "lacteo",
    }


def test_formulario_con_fecha_invalida_muestra_error_y_no_guarda(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    datos = _comida()
    datos["fecha_vencimiento"] = "no-es-una-fecha"

    respuesta = cliente.post("/web/comidas/nueva", data=datos)

    assert respuesta.status_code == 400
    assert "AAAA-MM-DD" in respuesta.text
    assert cliente.get("/estado").json()["heladera"] == []


def test_comidas_filtra_por_heladera_o_freezer(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/comidas/nueva", data=_comida("Bife"))
    cliente.post("/web/comidas/nueva", data=_comida("Helado", medio="congelada"))

    heladera = cliente.get("/web/comidas", params={"medio": "refrigerada"})
    assert heladera.status_code == 200
    assert "Bife" in heladera.text
    assert "Helado" not in heladera.text
    assert 'data-medio="refrigerada"' in heladera.text
    assert 'data-medio="congelada"' not in heladera.text

    freezer = cliente.get("/web/comidas", params={"medio": "congelada"})
    assert freezer.status_code == 200
    assert "Helado" in freezer.text
    assert "Bife" not in freezer.text
    assert 'data-medio="congelada"' in freezer.text
    assert 'data-medio="refrigerada"' not in freezer.text


def test_comidas_con_medio_invalido_muestra_error(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    respuesta = cliente.get("/web/comidas", params={"medio": "tibio"})

    assert respuesta.status_code == 400
    assert "Medio de conservación desconocido" in respuesta.text


def test_las_comidas_muestran_los_dos_compartimientos_juntos(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/comidas/nueva", data=_comida("Bife"))
    cliente.post("/web/comidas/nueva", data=_comida("Helado", medio="congelada"))

    comidas = cliente.get("/web/comidas")
    assert comidas.status_code == 200
    assert "data-heladera-3d" not in comidas.text
    assert "/web/estatico/heladera3d.js" not in comidas.text
    assert 'class="portada-heladera__accesos"' not in comidas.text
    assert 'data-medio="refrigerada"' in comidas.text
    assert 'data-medio="congelada"' in comidas.text
    assert "Bife" in comidas.text
    assert "Helado" in comidas.text
    assert 'data-vista-medio="refrigerada"' not in comidas.text

    filtrada = cliente.get("/web/comidas", params={"medio": "refrigerada"})
    assert "data-heladera-3d" not in filtrada.text
    assert "/web/estatico/heladera3d.js" not in filtrada.text
    assert "En todas las heladeras y freezers del hogar." in filtrada.text
    assert 'data-vista-medio="congelada"' not in filtrada.text

    assert "/web/estatico/heladera3d.js" not in cliente.get("/web/tareas").text
    assert cliente.get("/web/estatico/heladera3d.js").status_code == 404
    assert cliente.get("/web/estatico/vendor/three.module.js").status_code == 404


def test_las_acciones_vuelven_al_equipo_correspondiente(tmp_path):
    servicio = SistemaHogar(repositorio_de(tmp_path), HOGAR_TEST)
    cliente = TestClient(crear_app(servicio), follow_redirects=False)
    aparato_id = servicio.get_estado().get_aparatos()[0].get_id()

    alta = cliente.post(
        "/web/comidas/nueva",
        data={**_comida("Bife"), "lugar": f"{aparato_id}:refrigerada"},
    )
    assert alta.status_code == 303
    assert alta.headers["location"] == f"/web/comidas?aparato={aparato_id}"

    mover = cliente.post(
        "/web/comidas/mover",
        data={
            "nombre": "Bife",
            "aparato": aparato_id,
            "desde": "refrigerada",
            "hacia": "congelada",
        },
    )
    assert mover.status_code == 303
    assert mover.headers["location"] == f"/web/comidas?aparato={aparato_id}"

    quitar = cliente.post(
        "/web/comidas/quitar",
        data={"nombre": "Bife", "aparato": aparato_id, "medio": "congelada"},
    )
    assert quitar.status_code == 303
    assert quitar.headers["location"] == f"/web/comidas?aparato={aparato_id}"


def test_sin_equipo_las_acciones_siguen_volviendo_por_medio(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    alta = cliente.post("/web/comidas/nueva", data=_comida("Bife"))
    assert alta.status_code == 303
    assert alta.headers["location"].startswith("/web/comidas?aparato=")

    mover = cliente.post(
        "/web/comidas/mover",
        data={"nombre": "Bife", "desde": "refrigerada", "hacia": "congelada"},
    )
    assert mover.status_code == 303
    assert mover.headers["location"] == "/web/comidas?medio=refrigerada"

    quitar = cliente.post(
        "/web/comidas/quitar",
        data={"nombre": "Bife", "medio": "congelada"},
    )
    assert quitar.status_code == 303
    assert quitar.headers["location"] == "/web/comidas?medio=congelada"


def test_mover_y_quitar_comida_por_formulario(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/comidas/nueva", data=_comida())

    movida = cliente.post(
        "/web/comidas/mover",
        data={"nombre": "Bife", "desde": "refrigerada", "hacia": "congelada"},
    )

    assert movida.status_code == 303
    assert cliente.get("/comidas", params={"medio": "refrigerada"}).json() == []
    pagina = cliente.get("/web/comidas", params={"medio": "congelada"})
    assert "Freezer" in pagina.text
    assert "Mover a Heladera" in pagina.text

    quitada = cliente.post(
        "/web/comidas/quitar",
        data={"nombre": "bife", "medio": "congelada"},
    )

    assert quitada.status_code == 303
    assert cliente.get("/estado").json()["freezer"] == []


def test_tareas_por_formulario(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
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


def test_editar_la_tarea_vive_en_detalles_y_quitar_va_aparte(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar", "responsable": "Ana"})

    pagina = cliente.get("/web/tareas").text
    assert pagina.count('<summary><span aria-hidden="true">✎</span> Editar</summary>') == 1
    detalles = re.search(
        r'<details class="tarjeta__detalles">(?P<contenido>.*?)</details>',
        pagina,
        flags=re.DOTALL,
    )

    assert detalles is not None
    contenido = detalles.group("contenido")
    assert 'name="nuevo_nombre"' in contenido
    assert 'name="responsable"' in contenido
    assert 'name="fecha_limite"' in contenido
    assert "Guardar cambios" in contenido
    assert "Quitar tarea" not in contenido
    # Quitar queda fuera de «Editar», como acción peligrosa aparte.
    assert re.search(
        r'<form[^>]*class="tarjeta__quitar"[^>]*action="/web/tareas/quitar"',
        pagina,
        flags=re.DOTALL,
    )
    assert "Quitar tarea" in pagina
    assert 'id="responsables"' in pagina


def test_cada_tarjeta_tiene_boton_para_cambiar_de_estado(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar"})
    cliente.post("/web/tareas/nueva", data={"nombre": "Barrer"})

    pendiente = cliente.get("/web/tareas").text
    assert "Pasar a En curso" in pendiente
    assert 'class="tarjeta__hecho"' in pendiente
    assert ">Hecha</span>" in pendiente

    cliente.post("/web/tareas/estado", data={"nombre": "Barrer", "estado": "en_curso"})
    cliente.post("/web/tareas/estado", data={"nombre": "Lavar", "estado": "hecha"})
    actualizado = cliente.get("/web/tareas").text

    assert "Volver a Pendiente" in actualizado
    assert "Pasar a En curso" not in actualizado
    hecha = re.search(r'data-nombre="Lavar".*?</article>', actualizado, flags=re.DOTALL)
    assert hecha is not None
    assert ">Reabrir</span>" in hecha.group(0)
    assert "tarjeta__pasar" not in hecha.group(0)
    en_curso = re.search(r'data-nombre="Barrer".*?</article>', actualizado, flags=re.DOTALL)
    assert en_curso is not None
    assert "Volver a Pendiente" in en_curso.group(0)


def test_editar_tarea_desde_el_tablero(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar"})
    cliente.post("/web/tareas/nueva", data={"nombre": "Barrer"})

    respuesta = cliente.post(
        "/web/tareas/editar",
        data={
            "nombre": "Lavar",
            "nuevo_nombre": "Lavar los platos",
            "responsable": "Ana",
            "fecha_limite": "2026-12-01",
        },
    )

    assert respuesta.status_code == 303
    tarea = next(
        t for t in cliente.get("/tareas").json() if t["nombre"] == "Lavar los platos"
    )
    assert tarea["responsable"] == "Ana"
    assert tarea["fecha_limite"] == "2026-12-01"

    # Vaciar responsable y fecha también es una edición válida.
    cliente.post(
        "/web/tareas/editar",
        data={"nombre": "Lavar los platos", "nuevo_nombre": "Lavar los platos"},
    )
    tarea = next(
        t for t in cliente.get("/tareas").json() if t["nombre"] == "Lavar los platos"
    )
    assert tarea["responsable"] is None
    assert tarea["fecha_limite"] is None

    duplicada = cliente.post(
        "/web/tareas/editar",
        data={"nombre": "Lavar los platos", "nuevo_nombre": "Barrer"},
    )
    assert duplicada.status_code == 400
    assert "Ya existe la tarea" in duplicada.text


def test_cada_tarjeta_permite_completarse_o_reabrirse_sin_arrastrar(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar"})

    pendiente = cliente.get("/web/tareas").text
    assert 'class="tarjeta__alternar"' in pendiente
    assert 'value="hecha"' in pendiente
    assert "Marcar Lavar como hecha" in pendiente

    cliente.post("/web/tareas/estado", data={"nombre": "Lavar", "estado": "hecha"})
    hecha = cliente.get("/web/tareas").text
    assert "Reabrir Lavar" in hecha
    assert 'value="pendiente"' in hecha


def test_el_tablero_muestra_progreso_y_avatares(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar", "responsable": "Ana Paz"})
    cliente.post("/web/tareas/nueva", data={"nombre": "Barrer"})
    cliente.post("/web/tareas/estado", data={"nombre": "Barrer", "estado": "hecha"})

    pagina = cliente.get("/web/tareas").text

    assert 'class="tablero__avatar"' not in pagina
    assert 'class="tarjeta__avatar" aria-hidden="true">AP<' in pagina
    assert '<strong data-progreso-texto>1 de 2</strong>' in pagina
    assert 'role="progressbar"' in pagina
    assert 'style="width: 50%"' in pagina
    assert "actualizarProgreso" in cliente.get("/web/estatico/efectos.js").text


def test_el_tablero_se_puede_buscar_y_filtrar(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    dia = hoy()
    cliente.post(
        "/web/tareas/nueva",
        data={"nombre": "Lavar", "responsable": "Ana", "fecha_limite": dia.isoformat()},
    )
    cliente.post(
        "/web/tareas/nueva",
        data={"nombre": "Barrer", "fecha_limite": (dia - timedelta(days=3)).isoformat()},
    )

    pagina = cliente.get("/web/tareas").text

    assert 'id="buscar-tarea"' in pagina
    assert 'data-filtro="vencidas"' in pagina
    assert 'data-filtro="semana"' in pagina
    assert 'data-filtro="sin-responsable"' in pagina
    assert 'data-vencida="1"' in pagina
    assert 'data-proxima="1"' in pagina
    assert 'data-buscar="lavar ana"' in pagina
    assert 'id="conteo-filtrado"' in pagina
    assert "data-limpiar-filtros" in pagina
    assert 'data-filtro="todas"' not in pagina
    javascript = cliente.get("/web/estatico/efectos.js").text
    assert "aplicarFiltro" in javascript
    assert ".tarjeta:not([hidden])" in javascript


def test_quitar_pide_confirmacion_sin_poner_el_nombre_en_el_js(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Ana's cuarto"})

    pagina = cliente.get("/web/tareas").text

    assert 'data-confirmar="¿Quitar la tarea Ana&#39;s cuarto?"' in pagina
    assert "onsubmit=" not in pagina
    assert 'id="confirmar-panel"' in pagina
    assert "data-confirmar-texto" in pagina
    assert "data-confirmar-aceptar" in pagina
    assert "Cancelar" in pagina
    javascript = cliente.get("/web/estatico/efectos.js").text
    assert "form[data-confirmar]" in javascript
    assert "window.confirm" not in javascript


def test_tareas_se_agrupan_en_un_tablero_de_tres_columnas(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar los platos"})
    cliente.post("/web/tareas/nueva", data={"nombre": "Regar las plantas"})
    cliente.post("/web/tareas/nueva", data={"nombre": "Pagar la luz"})
    cliente.post(
        "/web/tareas/estado",
        data={"nombre": "Regar las plantas", "estado": "en_curso"},
    )
    cliente.post(
        "/web/tareas/estado",
        data={"nombre": "Pagar la luz", "estado": "hecha"},
    )

    pagina = cliente.get("/web/tareas")

    assert pagina.text.count('class="tablero__columna aparecer"') == 3
    for estado in ("pendiente", "en_curso", "hecha"):
        assert f'data-estado="{estado}"' in pagina.text
    assert re.search(
        r'data-estado="pendiente".*?Lavar los platos', pagina.text, flags=re.DOTALL
    )
    assert re.search(r'data-estado="en_curso".*?Regar las plantas', pagina.text, flags=re.DOTALL)
    assert re.search(r'data-estado="hecha".*?Pagar la luz', pagina.text, flags=re.DOTALL)
    assert "Hecha" in pagina.text
    assert 'data-nombre="Lavar los platos"' in pagina.text
    assert 'id="formulario-mover"' in pagina.text
    assert "→ Hecha" not in pagina.text


def test_el_tablero_prepara_el_movimiento_sin_recargar(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post(
        "/web/tareas/nueva", data={"nombre": "Lavar", "fecha_limite": "2026-12-01"}
    )

    pagina = cliente.get("/web/tareas")
    javascript = cliente.get("/web/estatico/efectos.js").text
    estilos = cliente.get("/web/estatico/estilos.css").text

    assert 'id="aviso-tablero"' in pagina.text
    assert 'data-fecha-limite="2026-12-01"' in pagina.text
    assert 'id="formulario-mover"' in pagina.text
    assert "X-OkaSan-Tablero" in javascript
    assert "fetch(formularioMover.action" in javascript
    # Mover no debe repetir la animación de entrada: haría parpadear la tarjeta.
    assert "tarjeta--movida" in javascript
    assert 'classList.add("aparecer")' not in javascript
    assert "@keyframes destacar" in estilos


def test_estado_de_tarea_invalido_muestra_error(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar"})

    respuesta = cliente.post(
        "/web/tareas/estado",
        data={"nombre": "Lavar", "estado": "desconocido"},
    )

    assert respuesta.status_code == 400
    assert "Estado de tarea desconocido" in respuesta.text


def test_mover_tarea_desde_el_tablero_responde_sin_redirigir(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar"})

    respuesta = cliente.post(
        "/web/tareas/estado",
        data={"nombre": "Lavar", "estado": "en_curso"},
        headers={"X-OkaSan-Tablero": "1"},
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == {"nombre": "Lavar", "estado": "en_curso"}
    assert cliente.get("/tareas").json()[0]["estado"] == "en_curso"


def test_el_tablero_recibe_el_error_en_json(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    cliente.post("/web/tareas/nueva", data={"nombre": "Lavar"})

    respuesta = cliente.post(
        "/web/tareas/estado",
        data={"nombre": "Lavar", "estado": "desconocido"},
        headers={"X-OkaSan-Tablero": "1"},
    )

    assert respuesta.status_code == 400
    assert "Estado de tarea desconocido" in respuesta.json()["detalle"]


def test_la_web_muestra_vencimientos_y_ordena_las_comidas(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    for nombre, fecha in fechas_de_vencimiento(hoy()):
        datos = _comida(nombre)
        datos["tipo"] = "otro"
        if fecha is not None:
            datos["fecha_vencimiento"] = fecha.isoformat()
        assert cliente.post("/web/comidas/nueva", data=datos).status_code == 303

    texto = cliente.get("/web/comidas", params={"medio": "refrigerada"}).text

    for etiqueta in ("Vencida", "Vence en 2 días", "Vence en 20 días", "sin fecha"):
        assert etiqueta in texto
    posiciones = [texto.index(f">{nombre}</td>") for nombre in ORDEN_POR_VENCIMIENTO]
    assert posiciones == sorted(posiciones)


def test_la_web_muestra_vencimientos_y_ordena_las_tareas(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    dia = hoy()
    casos = (("Lejana", 20), ("Vencida", -1), ("Hoy", 0), ("SinFecha", None), ("HechaVieja", -5))
    for nombre, dias in casos:
        cuerpo = {"nombre": nombre}
        if dias is not None:
            cuerpo["fecha_limite"] = (dia + timedelta(days=dias)).isoformat()
        assert cliente.post("/tareas", json=cuerpo).status_code == 201
    assert cliente.patch(
        "/tareas/HechaVieja/estado", json={"estado": "hecha"}
    ).status_code == 200

    texto = cliente.get("/web/tareas").text

    for etiqueta in ("Vencida", ">Hoy<", fecha_limite_legible(dia + timedelta(days=20)), "Sin fecha"):
        assert etiqueta in texto
    posiciones = [
        texto.index(f'data-nombre="{nombre}"') for nombre in ("Vencida", "Hoy", "Lejana", "SinFecha")
    ]
    assert posiciones == sorted(posiciones)
    hecha = re.search(r'data-nombre="HechaVieja".*?</article>', texto, flags=re.DOTALL)
    assert hecha is not None
    assert "Vencida" not in hecha.group(0)


def test_la_pagina_de_tareas_permite_dictar(tmp_path):
    texto = cliente_web(repositorio_de(tmp_path)).get("/web/tareas").text

    assert 'id="voz"' in texto
    assert 'id="voz-micro"' in texto
    assert "que Ana cocine mañana" in texto


def test_la_pagina_de_comidas_permite_dictar(tmp_path):
    texto = cliente_web(repositorio_de(tmp_path)).get("/web/comidas").text

    assert 'id="voz"' in texto
    assert 'id="voz-micro"' in texto
    assert "agregá dos yogures a la heladera" in texto


def test_el_inicio_permite_dictar_desde_la_barra(tmp_path):
    texto = cliente_web(repositorio_de(tmp_path)).get("/web").text

    assert 'class="barra-voz"' in texto
    assert 'id="voz"' in texto
    assert 'id="voz-onda"' in texto
    assert 'id="voz-cerrar"' in texto
    assert 'data-voz-ejemplo="Guardá carne picada en el freezer"' in texto
    # El panel de la barra es el único bloque de voz: dos copias romperían los ids.
    assert texto.count('id="voz"') == 1
    # El botón de dictar vive en la barra superior, junto a Compartir y el tema,
    # para que no tape tarjetas ni campos en el celular.
    assert texto.index('<header class="barra">') < texto.index('class="barra-voz"')
    assert texto.index('class="barra-voz"') < texto.index("</header>")


def test_al_parar_el_dictado_la_frase_se_interpreta_una_sola_vez(tmp_path):
    javascript = cliente_web(repositorio_de(tmp_path)).get("/web/estatico/efectos.js").text

    # Parar solo detiene. El cierre normal del micrófono tampoco interpreta:
    # lo vuelve a abrir y espera una pausa, para dejar seguir hablando. La
    # interpretación sale de un único temporizador.
    parar = javascript.split("const detenerEscucha = () => {", 1)[1].split("};", 1)[0]
    assert "interpretar(" not in parar
    assert "setTimeout(interpretarYParar, PAUSA_MS)" in javascript
    assert "huboFinal" not in javascript


def test_el_dictado_no_se_duplica_en_las_otras_paginas(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    for ruta in ("/web/comidas", "/web/tareas"):
        texto = cliente.get(ruta).text
        assert 'class="barra-voz"' in texto
        assert texto.count('id="voz"') == 1


def _cliente_con_freezer_extra(tmp_path):
    """Un hogar con la heladera de siempre y un freezer suelto en el garage."""
    servicio = SistemaHogar(repositorio_de(tmp_path), HOGAR_TEST)
    servicio.get_estado().agregar_aparato(Aparato.crear("Freezer garage", frio=False))
    servicio.guardar()
    return TestClient(crear_app(servicio), follow_redirects=False), servicio


def test_la_pagina_muestra_cada_equipo_con_su_nombre_y_compartimiento(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    cocina, garage = servicio.get_estado().get_aparatos()
    cliente.post("/web/comidas/nueva", data=_comida("Bife"))
    cliente.post(
        "/web/comidas/nueva",
        data={**_comida("Helado", medio="congelada"), "lugar": f"{garage.get_id()}:congelada"},
    )

    pagina = cliente.get("/web/comidas").text

    assert f'data-aparato="{cocina.get_id()}"' in pagina
    assert f'data-aparato="{garage.get_id()}"' in pagina
    assert "Freezer garage" in pagina
    assert "Frío" in pagina
    assert "Bife" in pagina
    assert "Helado" in pagina
    # El freezer del garage no ofrece mover a heladera: no tiene ese compartimiento.
    panel_garage = pagina.split(f'data-aparato="{garage.get_id()}"', 1)[1]
    assert "Mover a Heladera" not in panel_garage.split("</section>", 1)[0]


def test_cada_equipo_agrupa_sus_compartimientos(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    cocina, garage = servicio.get_estado().get_aparatos()

    pagina = cliente.get("/web/comidas").text

    # Un bloque por equipo, con su nombre y su propio botón de agregar.
    assert f'data-grupo="{cocina.get_id()}"' in pagina
    assert f'data-grupo="{garage.get_id()}"' in pagina
    assert f'href="/web/comidas/nueva?aparato={garage.get_id()}"' in pagina
    # Adentro del bloque del garage no entra ningún panel de la heladera.
    grupo_garage = pagina.split(f'data-grupo="{garage.get_id()}"', 1)[1]
    assert f'data-aparato="{cocina.get_id()}"' not in grupo_garage


def test_agregar_desde_un_equipo_preselecciona_su_compartimiento(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    garage = servicio.get_estado().get_aparatos()[1]

    pagina = cliente.get(
        "/web/comidas/nueva", params={"aparato": garage.get_id()}
    ).text

    assert f'value="{garage.get_id()}:congelada" selected' in pagina


def test_elegir_un_equipo_muestra_solo_sus_compartimientos(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    cocina, garage = servicio.get_estado().get_aparatos()

    pagina = cliente.get("/web/comidas", params={"aparato": garage.get_id()}).text

    assert f'data-aparato="{garage.get_id()}"' in pagina
    assert f'data-aparato="{cocina.get_id()}"' not in pagina
    assert "Freezer garage" in pagina
    # El botón «Todas» devuelve la página completa.
    assert 'data-filtros-equipos' in pagina
    assert 'href="/web/comidas"' in pagina


def test_los_filtros_de_comidas_separan_equipo_y_estado(tmp_path):
    cliente, _servicio = _cliente_con_freezer_extra(tmp_path)
    cliente.post("/web/comidas/nueva", data=_comida("Bife"))

    pagina = cliente.get("/web/comidas").text

    assert '<span class="filtros__rotulo">Equipo</span>' in pagina
    assert '<span class="filtros__rotulo">Estado</span>' in pagina
    assert 'data-filtro="todas"' not in pagina
    assert "Vence pronto" in pagina
    assert "«Vence pronto»: en los próximos 7 días." in pagina
    assert "«Fecha estimada»: OkaSan calculó el vencimiento" in pagina
    assert "data-limpiar-filtros" in pagina
    # Quitar dice su nombre en vez de una cruz sola.
    assert 'aria-label="Quitar Bife"' in pagina
    assert re.search(
        r'class="boton--quitar-texto"[^>]*>\s*Quitar\s*</button>', pagina, flags=re.DOTALL
    )
    javascript = cliente.get("/web/estatico/efectos.js").text
    assert "botonLimpiar" in javascript
    assert "Limpiar filtros" in pagina


def test_el_error_de_comida_se_muestra_adentro_del_formulario(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    datos = _comida()
    datos["fecha_vencimiento"] = "no-es-una-fecha"

    respuesta = cliente.post("/web/comidas/nueva", data=datos)

    assert respuesta.status_code == 400
    assert "AAAA-MM-DD" in respuesta.text
    assert respuesta.text.index("AAAA-MM-DD") > respuesta.text.index("<form")
    assert 'id="error-comida"' in respuesta.text
    assert 'data-error-formulario' in respuesta.text
    assert 'data-formulario-con-error="fecha_vencimiento"' in respuesta.text
    assert "novalidate" not in respuesta.text
    assert respuesta.text.count('role="alert"') == 1


def test_el_error_de_tarea_se_muestra_adentro_del_formulario(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    respuesta = cliente.post("/web/tareas/nueva", data={"nombre": "   "})

    assert respuesta.status_code == 400
    assert 'id="error-tarea"' in respuesta.text
    assert 'data-error-formulario' in respuesta.text
    assert 'data-formulario-con-error="nombre"' in respuesta.text
    assert "novalidate" not in respuesta.text
    assert respuesta.text.count('role="alert"') == 1
    javascript = cliente.get("/web/estatico/efectos.js").text
    assert "data-formulario-con-error" in javascript
    assert "aria-invalid" in javascript


def test_volver_es_un_enlace_junto_al_titulo(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    comida = cliente.get("/web/comidas/nueva").text
    assert 'class="volver" href="/web/comidas"' in comida
    assert '<span aria-hidden="true">←</span> Comidas' in comida
    assert "Solo para pescados" in comida
    assert "Solo para frutas y verduras" in comida

    tarea = cliente.get("/web/tareas/nueva").text
    assert 'class="volver" href="/web/tareas"' in tarea
    assert '<span aria-hidden="true">←</span> Tareas' in tarea


def test_los_textos_hablan_de_heladera_o_freezer(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))

    equipos = cliente.get("/web/aparatos").text
    assert "Cada heladera o freezer tiene un nombre." in equipos
    assert "Agregar heladera o freezer" in equipos
    assert "Nombre de la heladera o freezer" in equipos

    nueva = cliente.get("/web/comidas/nueva").text
    assert "Elegí en qué heladera o freezer y en qué compartimiento va" in nueva
    assert "Las heladeras y freezers de tu hogar." in nueva


def test_el_error_de_agregar_heladera_se_muestra_en_la_ventana(tmp_path):
    cliente, _servicio = _cliente_con_freezer_extra(tmp_path)

    respuesta = cliente.post(
        "/web/aparatos/nueva",
        data={"nombre": "Heladera", "compartimiento": "ambos"},
    )

    assert respuesta.status_code == 400
    ventana = respuesta.text.split('id="equipo-panel"', 1)[1]
    assert "Ya hay un aparato llamado" in ventana.split("</section>", 1)[0]
    assert respuesta.text.count("Ya hay un aparato llamado") == 1


def test_accesibilidad_basica_en_estilos_y_ventanas(tmp_path):
    cliente = cliente_web(repositorio_de(tmp_path))
    estilos = cliente.get("/web/estatico/estilos.css").text
    javascript = cliente.get("/web/estatico/efectos.js").text

    assert "--texto-suave: #6b6258" in estilos
    assert "min-height: 44px" in estilos
    assert "summary:focus-visible" in estilos
    assert "box-shadow: 0 0 0 3px var(--foco)" in estilos
    assert ".panel--formulario" in estilos
    assert "position: sticky" in estilos
    assert "mantenerFoco" in javascript
    assert 'ventanaEquipo.addEventListener("keydown"' in javascript
    assert 'panelVoz.addEventListener("keydown"' in javascript


def test_el_formulario_ofrece_cada_compartimiento_de_cada_equipo(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    cocina, garage = servicio.get_estado().get_aparatos()

    pagina = cliente.get("/web/comidas/nueva").text

    assert f'value="{cocina.get_id()}:refrigerada"' in pagina
    assert f'value="{cocina.get_id()}:congelada"' in pagina
    assert f'value="{garage.get_id()}:congelada"' in pagina
    assert f'value="{garage.get_id()}:refrigerada"' not in pagina
    assert "Heladera · Frío" in pagina
    assert "Freezer garage · Freezer" in pagina


def test_agregar_comida_en_el_freezer_del_garage_va_a_ese_equipo(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    cocina, garage = servicio.get_estado().get_aparatos()

    respuesta = cliente.post(
        "/web/comidas/nueva",
        data={**_comida("Helado", medio="congelada"), "lugar": f"{garage.get_id()}:congelada"},
    )

    assert respuesta.status_code == 303
    assert (
        garage.get_contenedor(MedioConservacion.CONGELADA).get_comida_por_nombre("Helado")
        is not None
    )
    assert cocina.get_contenedor(MedioConservacion.CONGELADA).get_comidas() == []


def test_la_pagina_de_equipos_lista_y_agrega_otro(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    cocina = servicio.get_estado().get_aparatos()[0]

    pagina = cliente.get("/web/aparatos")

    assert pagina.status_code == 200
    assert "Heladera" in pagina.text
    assert "Freezer garage" in pagina.text
    assert "Frío y freezer" in pagina.text
    assert "Solo freezer" in pagina.text
    assert f'href="/web/comidas?aparato={cocina.get_id()}"' in pagina.text
    assert 'action="/web/aparatos/nueva"' in pagina.text
    assert 'data-confirmar="¿Quitar Freezer garage?"' in pagina.text
    # El alta vive en una ventana: la página solo muestra el botón que la abre.
    assert 'href="/web/aparatos?nuevo=1"' in pagina.text
    assert "data-abrir-equipo" in pagina.text
    assert 'role="dialog"' in pagina.text
    ventana = pagina.text.split('id="equipo-panel"', 1)[1].split(">", 1)[0]
    assert "hidden" in ventana
    # Sin JavaScript, el mismo enlace deja la ventana abierta al cargar.
    abierta = cliente.get("/web/aparatos?nuevo=1").text
    ventana_abierta = abierta.split('id="equipo-panel"', 1)[1].split(">", 1)[0]
    assert "hidden" not in ventana_abierta

    respuesta = cliente.post(
        "/web/aparatos/nueva",
        data={"nombre": "Heladera patio", "compartimiento": "frio"},
    )

    assert respuesta.status_code == 303
    nuevo = servicio.get_estado().get_aparatos()[-1]
    assert nuevo.get_nombre() == "Heladera patio"
    assert nuevo.descripcion() == "Solo frío"


def test_la_pagina_de_equipos_renombra_y_quita_solo_si_esta_vacio(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    garage = servicio.get_estado().get_aparatos()[1]

    renombrado = cliente.post(
        "/web/aparatos/renombrar",
        data={"aparato": garage.get_id(), "nombre": "Freezer del patio"},
    )
    assert renombrado.status_code == 303
    assert garage.get_nombre() == "Freezer del patio"

    cliente.post(
        "/web/comidas/nueva",
        data={
            **_comida("Helado", medio="congelada"),
            "lugar": f"{garage.get_id()}:congelada",
        },
    )
    con_comida = cliente.post(
        "/web/aparatos/quitar", data={"aparato": garage.get_id()}
    )
    assert con_comida.status_code == 400
    assert "todavía tiene comidas" in con_comida.text
    assert len(servicio.get_estado().get_aparatos()) == 2

    cliente.post(
        "/web/comidas/quitar",
        data={"nombre": "Helado", "medio": "congelada", "aparato": garage.get_id()},
    )
    vacio = cliente.post("/web/aparatos/quitar", data={"aparato": garage.get_id()})
    assert vacio.status_code == 303
    assert len(servicio.get_estado().get_aparatos()) == 1


def test_no_se_puede_quitar_el_ultimo_equipo_ni_repetir_su_nombre(tmp_path):
    servicio = SistemaHogar(repositorio_de(tmp_path), HOGAR_TEST)
    cliente = TestClient(crear_app(servicio), follow_redirects=False)
    aparato_id = servicio.get_estado().get_aparatos()[0].get_id()

    ultimo = cliente.post("/web/aparatos/quitar", data={"aparato": aparato_id})
    assert ultimo.status_code == 400
    assert "al menos un aparato" in ultimo.text

    repetido = cliente.post(
        "/web/aparatos/nueva",
        data={"nombre": "Heladera", "compartimiento": "ambos"},
    )
    assert repetido.status_code == 400
    assert "Ya hay un aparato llamado" in repetido.text


def test_elegir_un_compartimiento_que_el_equipo_no_tiene_muestra_error(tmp_path):
    cliente, servicio = _cliente_con_freezer_extra(tmp_path)
    garage = servicio.get_estado().get_aparatos()[1]

    respuesta = cliente.post(
        "/web/comidas/nueva",
        data={**_comida("Helado"), "lugar": f"{garage.get_id()}:refrigerada"},
    )

    assert respuesta.status_code == 400
    assert "no tiene" in respuesta.text
    assert garage.get_contenedor(MedioConservacion.CONGELADA).get_comidas() == []
