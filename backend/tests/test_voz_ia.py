"""Tests del intérprete con modelo: sin red, con el pedido simulado."""

import json
from datetime import date

import pytest

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida
from app.voz import ia
from app.voz.modelos import Accion

HOY = date(2026, 12, 8)


@pytest.fixture(autouse=True)
def clave(monkeypatch, sin_clave_de_ia):
    monkeypatch.setenv(ia.VARIABLE_CLAVE, "clave-de-prueba")


def servir(monkeypatch, *propuestas, texto=None):
    """Reemplaza el pedido HTTP por una respuesta fija."""
    carga = texto if texto is not None else json.dumps({"propuestas": list(propuestas)})
    monkeypatch.setattr(ia, "_pedir", lambda *_args: carga)


def test_sin_clave_no_llama_al_modelo(monkeypatch):
    monkeypatch.delenv(ia.VARIABLE_CLAVE)

    def no_llamar(*_args):
        raise AssertionError("no se debía llamar al modelo")

    monkeypatch.setattr(ia, "_pedir", no_llamar)

    assert ia.interpretar_con_ia("agregá leche", hoy=HOY) is None


def test_una_frase_con_comidas_y_tarea_se_convierte_en_propuestas(monkeypatch):
    servir(
        monkeypatch,
        {
            "accion": "agregar_comida",
            "nombre": "Manzanas",
            "cantidad": 2,
            "medio": "refrigerada",
            "tipo": "fruta",
        },
        {
            "accion": "agregar_tarea",
            "nombre": "Limpiar el quincho",
            "responsable": "Ale",
            "fecha_limite": "2026-12-11",
        },
    )

    propuestas = ia.interpretar_con_ia("dos manzanas y limpiar el quincho", hoy=HOY)

    assert [(p.accion, p.nombre) for p in propuestas] == [
        (Accion.AGREGAR_COMIDA, "Manzanas"),
        (Accion.AGREGAR_TAREA, "Limpiar el quincho"),
    ]
    assert propuestas[0].cantidad == 2
    assert propuestas[0].tipo is TipoComida.FRUTA
    assert propuestas[1].responsable == "Ale"
    assert propuestas[1].fecha_limite == date(2026, 12, 11)


def test_una_comida_sin_medio_usa_la_heladera_y_avisa(monkeypatch):
    servir(monkeypatch, {"accion": "agregar_comida", "nombre": "Leche"})

    propuesta = ia.interpretar_con_ia("agregá leche", hoy=HOY)[0]

    assert propuesta.medio is MedioConservacion.REFRIGERADA
    assert propuesta.cantidad == 1
    assert any("heladera" in aviso for aviso in propuesta.avisos)


def test_medio_kilo_se_guarda_como_una_unidad_y_avisa(monkeypatch):
    servir(
        monkeypatch,
        {
            "accion": "agregar_comida",
            "nombre": "Carne",
            "cantidad": "medio",
            "medio": "congelada",
        },
    )

    propuesta = ia.interpretar_con_ia("medio kilo de carne al freezer", hoy=HOY)[0]

    assert propuesta.cantidad == 1
    assert any("medio kilo" in aviso for aviso in propuesta.avisos)


def test_mover_solo_con_destino_deduce_el_origen(monkeypatch):
    servir(
        monkeypatch,
        {"accion": "mover_comida", "nombre": "Leche", "hacia": "congelada"},
    )

    propuesta = ia.interpretar_con_ia("pasá la leche al freezer", hoy=HOY)[0]

    assert propuesta.desde is MedioConservacion.REFRIGERADA
    assert propuesta.hacia is MedioConservacion.CONGELADA


def test_una_respuesta_que_no_es_json_vuelve_a_las_reglas(monkeypatch):
    servir(monkeypatch, texto="no sé")

    assert ia.interpretar_con_ia("agregá leche", hoy=HOY) is None


def test_acepta_el_json_dentro_de_un_bloque_de_codigo(monkeypatch):
    servir(
        monkeypatch,
        texto='```json\n{"propuestas": [{"accion": "marcar_hecha", "nombre": "Lavar los platos"}]}\n```',
    )

    propuesta = ia.interpretar_con_ia("terminé de lavar los platos", hoy=HOY)[0]

    assert propuesta.accion is Accion.MARCAR_HECHA
    assert propuesta.nombre == "Lavar los platos"


def test_una_accion_desconocida_se_descarta_y_queda_lo_demas(monkeypatch):
    servir(
        monkeypatch,
        {"accion": "volar", "nombre": "Leche"},
        {"accion": "agregar_comida", "nombre": "Pan", "medio": "refrigerada"},
    )

    propuestas = ia.interpretar_con_ia("leche y pan", hoy=HOY)

    assert [p.nombre for p in propuestas] == ["Pan"]


def test_no_copia_los_nombres_del_ejemplo_del_prompt(monkeypatch):
    servir(
        monkeypatch,
        {
            "accion": "agregar_comida",
            "nombre": "Manzanas",
            "cantidad": 4,
            "medio": "refrigerada",
        },
        {
            "accion": "agregar_comida",
            "nombre": "Ojo de bife",
            "cantidad": 1,
            "medio": "refrigerada",
        },
    )

    propuestas = ia.interpretar_con_ia(
        "quería agregar cuatro manzanas en heladera", hoy=HOY
    )

    assert [p.nombre for p in propuestas] == ["Manzanas"]


def test_si_todos_los_nombres_son_inventados_vuelve_a_las_reglas(monkeypatch):
    servir(monkeypatch, {"accion": "agregar_comida", "nombre": "Ojo de bife"})

    assert (
        ia.interpretar_con_ia("quería agregar cuatro manzanas en heladera", hoy=HOY)
        is None
    )


def test_los_avisos_se_calculan_y_no_se_copian_del_modelo(monkeypatch):
    servir(
        monkeypatch,
        {
            "accion": "agregar_comida",
            "nombre": "Manzanas",
            "cantidad": 4,
            "medio": "refrigerada",
            "avisos": ["Asumí la heladera: no dijiste dónde guardarla."],
        },
    )

    propuesta = ia.interpretar_con_ia("cuatro manzanas en heladera", hoy=HOY)[0]

    assert propuesta.avisos == ()


def test_el_pedido_lleva_un_agente_propio(monkeypatch):
    """Cloudflare bloquea el agente por defecto de urllib con un 403."""
    capturado = {}

    class Respuesta:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"choices": [{"message": {"content": "{}"}}]}'

    def abrir(pedido, timeout):
        capturado["pedido"] = pedido
        return Respuesta()

    monkeypatch.setattr(ia.urllib.request, "urlopen", abrir)

    ia.interpretar_con_ia("agregá leche", hoy=HOY)

    assert capturado["pedido"].get_header("User-agent") == ia.AGENTE


def test_sin_propuestas_validas_vuelve_a_las_reglas(monkeypatch):
    servir(monkeypatch, {"accion": "agregar_comida"})

    assert ia.interpretar_con_ia("agregá leche", hoy=HOY) is None


def test_el_limite_de_cupo_se_informa_como_tal(monkeypatch):
    """Groq responde 429 cuando se agota el plan gratis."""

    def pedir(*_args):
        raise ia.urllib.error.HTTPError(
            "https://api.groq.com", 429, "demasiados pedidos", None, None
        )

    monkeypatch.setattr(ia, "_pedir", pedir)

    assert ia.interpretar("agregá leche", hoy=HOY) == (None, ia.MOTIVO_CUOTA)


def test_otra_falla_no_se_confunde_con_el_cupo(monkeypatch):
    def pedir(*_args):
        raise OSError("sin red")

    monkeypatch.setattr(ia, "_pedir", pedir)

    assert ia.interpretar("agregá leche", hoy=HOY) == (None, ia.MOTIVO_ERROR)
