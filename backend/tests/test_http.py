"""Tests del adaptador HTTP: rutas, traducción de errores y persistencia."""

import json

import pytest

from app.adaptadores.errores import ErrorDeDatosGuardados
from app.adaptadores.mapper import VERSION_FORMATO
from app.domain.fechas import hoy
from app.sistemas import SistemaHogar
from tests.ayudas import (
    DIAS_POR_VENCIMIENTO,
    HOGAR_TEST,
    ORDEN_POR_VENCIMIENTO,
    RepositorioQueFalla,
    archivo_de,
    cliente_api,
    fechas_de_vencimiento,
    repositorio_de,
)


def test_health_responde_sin_necesidad_de_datos(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok"}


def test_get_estado_vacio(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).get("/estado")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "version": VERSION_FORMATO,
        "heladera": [],
        "freezer": [],
        "tareas": [],
    }


def test_agregar_comida_se_guarda_y_otra_sesion_la_ve(tmp_path):
    repositorio = repositorio_de(tmp_path)
    cliente = cliente_api(repositorio)

    respuesta = cliente.post(
        "/comidas",
        json={"nombre": "Bife", "cantidad": 2, "medio": "refrigerada", "tipo": "carne"},
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["tipo"] == "carne"
    assert respuesta.json()["fecha_es_estimada"] is True

    otra_sesion = cliente_api(repositorio)
    comidas = otra_sesion.get("/comidas", params={"medio": "refrigerada"}).json()
    assert [comida["nombre"] for comida in comidas] == ["Bife"]


def test_la_api_puede_elegir_el_equipo(tmp_path):
    repositorio = repositorio_de(tmp_path)
    cliente = cliente_api(repositorio)
    cliente.post(
        "/web/aparatos/nueva",
        data={"nombre": "Freezer garage", "compartimiento": "freezer"},
    )
    estado = SistemaHogar(repositorio, HOGAR_TEST).get_estado()
    cocina, garage = estado.get_aparatos()

    alta = cliente.post(
        "/comidas",
        json={
            "nombre": "Helado",
            "cantidad": 1,
            "medio": "congelada",
            "tipo": "otro",
            "aparato": garage.get_id(),
        },
    )

    assert alta.status_code == 201
    assert cliente.get(
        "/comidas", params={"medio": "congelada", "aparato": garage.get_id()}
    ).json()[0]["nombre"] == "Helado"
    assert cliente.get(
        "/comidas", params={"medio": "congelada", "aparato": cocina.get_id()}
    ).json() == []
    assert cliente.delete(
        "/comidas/Helado",
        params={"medio": "congelada", "aparato": garage.get_id()},
    ).status_code == 200


def test_agregar_misma_comida_suma_la_cantidad(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    cuerpo = {
        "nombre": "Bife",
        "cantidad": 2,
        "medio": "refrigerada",
        "tipo": "carne",
    }

    assert cliente.post("/comidas", json=cuerpo).status_code == 201
    assert cliente.post("/comidas", json=cuerpo).status_code == 201

    comidas = cliente.get("/comidas", params={"medio": "refrigerada"}).json()
    assert len(comidas) == 1
    assert comidas[0]["cantidad"] == 4


def test_agregar_nombre_equivalente_con_espacios_suma_la_cantidad(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    cuerpo = {
        "nombre": "Vacio",
        "cantidad": 2,
        "medio": "congelada",
        "tipo": "carne",
    }

    assert cliente.post("/comidas", json=cuerpo).status_code == 201
    assert cliente.post("/comidas", json={**cuerpo, "nombre": "Va cio"}).status_code == 201

    comidas = cliente.get("/comidas", params={"medio": "congelada"}).json()
    assert len(comidas) == 1
    assert comidas[0]["nombre"] == "Vacio"
    assert comidas[0]["cantidad"] == 4


def test_los_datos_propios_de_las_subclases_viajan_por_http(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))

    pescado = cliente.post(
        "/comidas",
        json={
            "nombre": "Merluza",
            "cantidad": 1,
            "medio": "congelada",
            "tipo": "pescado",
            "origen": "mar",
        },
    )
    fruta = cliente.post(
        "/comidas",
        json={
            "nombre": "Manzanas",
            "cantidad": 3,
            "medio": "congelada",
            "tipo": "fruta",
            "temporada": "otoño",
        },
    )

    assert pescado.json()["origen"] == "mar"
    assert fruta.json()["temporada"] == "otoño"
    assert all(
        comida["fecha_es_estimada"]
        for comida in cliente.get("/comidas", params={"medio": "congelada"}).json()
    )


def test_pasta_y_lacteo_se_conservan_al_reabrir(tmp_path):
    repositorio = repositorio_de(tmp_path)
    cliente = cliente_api(repositorio)

    for nombre, tipo in (("Fideos", "pasta"), ("Leche", "lacteo")):
        respuesta = cliente.post(
            "/comidas",
            json={
                "nombre": nombre,
                "cantidad": 1,
                "medio": "refrigerada",
                "tipo": tipo,
            },
        )
        assert respuesta.json()["tipo"] == tipo

    otra_sesion = cliente_api(repositorio)
    guardadas = otra_sesion.get("/comidas", params={"medio": "refrigerada"}).json()
    assert {comida["nombre"]: comida["tipo"] for comida in guardadas} == {
        "Fideos": "pasta",
        "Leche": "lacteo",
    }


def test_mover_y_quitar_comida(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    cliente.post(
        "/comidas",
        json={"nombre": "Bife", "cantidad": 1, "medio": "refrigerada", "tipo": "carne"},
    )

    movida = cliente.post(
        "/comidas/mover",
        json={"nombre": "Bife", "desde": "refrigerada", "hacia": "congelada"},
    )

    assert movida.status_code == 200
    assert cliente.get("/comidas", params={"medio": "refrigerada"}).json() == []
    assert len(cliente.get("/comidas", params={"medio": "congelada"}).json()) == 1

    quitada = cliente.delete("/comidas/Bife", params={"medio": "congelada"})
    assert quitada.status_code == 200
    assert cliente.get("/comidas", params={"medio": "congelada"}).json() == []


def test_comida_inexistente_devuelve_404(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).delete("/comidas/Bife", params={"medio": "congelada"})

    assert respuesta.status_code == 404
    assert "detalle" in respuesta.json()


def test_mover_con_otra_unidad_devuelve_409_y_conserva_la_heladera(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    cliente.post(
        "/comidas",
        json={"nombre": "Bife", "cantidad": 3, "medio": "refrigerada", "tipo": "carne"},
    )
    cliente.post(
        "/comidas",
        json={
            "nombre": "Bife",
            "cantidad": 500,
            "unidad": "gramos",
            "medio": "congelada",
            "tipo": "carne",
        },
    )

    respuesta = cliente.post(
        "/comidas/mover",
        json={"nombre": "Bife", "desde": "refrigerada", "hacia": "congelada"},
    )

    assert respuesta.status_code == 409
    assert "otra unidad" in respuesta.json()["detalle"]
    heladera = cliente.get("/comidas", params={"medio": "refrigerada"}).json()
    assert [comida["cantidad"] for comida in heladera] == [3]
    freezer = cliente.get("/comidas", params={"medio": "congelada"}).json()
    assert [comida["cantidad"] for comida in freezer] == [500]


def test_tipo_distinto_con_el_mismo_nombre_devuelve_409(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    cliente.post(
        "/comidas",
        json={"nombre": "Manzanas", "cantidad": 1, "medio": "refrigerada", "tipo": "fruta"},
    )

    respuesta = cliente.post(
        "/comidas",
        json={"nombre": "Manzanas", "cantidad": 1, "medio": "refrigerada", "tipo": "carne"},
    )

    assert respuesta.status_code == 409


def test_datos_invalidos_devuelven_422(tmp_path):
    respuesta = cliente_api(repositorio_de(tmp_path)).post(
        "/comidas",
        json={"nombre": "Bife", "cantidad": 0, "medio": "refrigerada"},
    )

    assert respuesta.status_code == 422


def test_tareas_filtros_y_cambios(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    cliente.post(
        "/tareas",
        json={
            "nombre": "Barrer",
            "responsable": "Ana",
            "fecha_limite": "2026-11-26",
        },
    )
    cliente.post("/tareas", json={"nombre": "Lavar", "fecha_limite": "2026-11-28"})

    assert len(cliente.get("/tareas").json()) == 2
    assert len(cliente.get("/tareas/pendientes").json()) == 2
    vencidas = cliente.get(
        "/tareas/vencidas", params={"fecha_actual": "2026-11-27"}
    ).json()
    proximas = cliente.get(
        "/tareas/proximas", params={"fecha_actual": "2026-11-27"}
    ).json()
    assert [tarea["nombre"] for tarea in vencidas] == ["Barrer"]
    assert [tarea["nombre"] for tarea in proximas] == ["Lavar"]

    cambio = cliente.patch("/tareas/barrer/estado", json={"estado": "hecha"})
    assert cambio.status_code == 200
    assert cliente.get("/tareas/vencidas", params={"fecha_actual": "2026-11-27"}).json() == []

    asignada = cliente.put("/tareas/lavar/responsable", json={"nombre": "Ana"})
    assert asignada.json()["responsable"] == "Ana"
    sin_responsable = cliente.delete("/tareas/lavar/responsable")
    assert sin_responsable.json()["responsable"] is None

    assert cliente.delete("/tareas/Lavar").status_code == 200
    assert len(cliente.get("/tareas").json()) == 1


def test_tarea_duplicada_devuelve_409(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    cliente.post("/tareas", json={"nombre": "Barrer"})

    respuesta = cliente.post("/tareas", json={"nombre": " barrer "})

    assert respuesta.status_code == 409


def test_un_archivo_roto_falla_al_arrancar(tmp_path):
    ruta = archivo_de(tmp_path)
    ruta.write_text(json.dumps({"version": 99}), encoding="utf-8")

    with pytest.raises(ErrorDeDatosGuardados, match="Versión de datos"):
        SistemaHogar(repositorio_de(tmp_path), HOGAR_TEST)


def test_un_fallo_al_guardar_devuelve_500():
    cliente = cliente_api(RepositorioQueFalla())

    respuesta = cliente.post("/tareas", json={"nombre": "Barrer"})

    assert respuesta.status_code == 500
    assert respuesta.json()["detalle"] == "no se pudo guardar"


def test_la_api_ordena_comidas_y_muestra_los_dias_para_vencer(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    for nombre, fecha in fechas_de_vencimiento(hoy()):
        cuerpo = {"nombre": nombre, "cantidad": 1, "medio": "refrigerada", "tipo": "otro"}
        if fecha is not None:
            cuerpo["fecha_vencimiento"] = fecha.isoformat()
        assert cliente.post("/comidas", json=cuerpo).status_code == 201

    comidas = cliente.get("/comidas", params={"medio": "refrigerada"}).json()

    assert [comida["nombre"] for comida in comidas] == list(ORDEN_POR_VENCIMIENTO)
    assert [comida["dias_para_vencer"] for comida in comidas] == list(DIAS_POR_VENCIMIENTO)


def test_la_api_ordena_tareas_y_muestra_los_dias_para_vencer(tmp_path):
    cliente = cliente_api(repositorio_de(tmp_path))
    for nombre, fecha in fechas_de_vencimiento(hoy()):
        cuerpo = {"nombre": nombre}
        if fecha is not None:
            cuerpo["fecha_limite"] = fecha.isoformat()
        assert cliente.post("/tareas", json=cuerpo).status_code == 201

    tareas = cliente.get("/tareas").json()
    pendientes = cliente.get("/tareas/pendientes").json()

    assert [tarea["nombre"] for tarea in tareas] == list(ORDEN_POR_VENCIMIENTO)
    assert [tarea["nombre"] for tarea in pendientes] == list(ORDEN_POR_VENCIMIENTO)
    assert [tarea["dias_para_vencer"] for tarea in tareas] == list(DIAS_POR_VENCIMIENTO)
