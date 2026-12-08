"""Tests del intérprete: de una frase dictada a propuestas sin guardar nada."""

from datetime import date

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida
from app.voz.modelos import Accion
from app.voz.parser import interpretar

HOY = date(2026, 12, 8)  # martes


def una(texto: str):
    propuestas = interpretar(texto, hoy=HOY)

    assert len(propuestas) == 1, f"se esperaba una propuesta para {texto!r}: {propuestas}"
    return propuestas[0]


def test_agregar_comida_con_cantidad_y_medio():
    propuesta = una("agregá dos yogures a la heladera")

    assert propuesta.accion is Accion.AGREGAR_COMIDA
    assert propuesta.nombre == "Yogures"
    assert propuesta.cantidad == 2
    assert propuesta.medio is MedioConservacion.REFRIGERADA
    assert propuesta.tipo is TipoComida.LACTEO


def test_agregar_comida_al_freezer():
    propuesta = una("guardá carne picada en el freezer")

    assert propuesta.medio is MedioConservacion.CONGELADA
    assert propuesta.tipo is TipoComida.CARNE
    assert propuesta.cantidad == 1


def test_comida_sin_medio_asume_heladera_y_avisa():
    propuesta = una("poner leche")

    assert propuesta.medio is MedioConservacion.REFRIGERADA
    assert any("heladera" in aviso for aviso in propuesta.avisos)


def test_comida_sin_tipo_conocido_queda_como_otro():
    propuesta = una("agregá detergente a la heladera")

    assert propuesta.tipo is TipoComida.OTRO


def test_medio_kilo_se_guarda_como_una_unidad_y_avisa():
    propuesta = una("agregá medio kilo de carne al freezer")

    assert propuesta.cantidad == 1
    assert any("medio kilo" in aviso for aviso in propuesta.avisos)
    assert propuesta.tipo is TipoComida.CARNE


def test_dos_cosas_en_una_frase_generan_dos_propuestas():
    propuestas = interpretar("agregá leche y dos yogures a la heladera", hoy=HOY)

    assert [(propuesta.nombre, propuesta.cantidad) for propuesta in propuestas] == [
        ("Leche", 1),
        ("Yogures", 2),
    ]


def test_comprar_crea_una_tarea_aunque_nombre_un_alimento():
    propuesta = una("comprar leche")

    assert propuesta.accion is Accion.AGREGAR_TAREA
    assert propuesta.nombre == "Comprar leche"


def test_tarea_con_fecha_relativa():
    propuesta = una("limpiar el baño el viernes")

    assert propuesta.accion is Accion.AGREGAR_TAREA
    assert propuesta.nombre == "Limpiar el baño"
    assert propuesta.fecha_limite == date(2026, 12, 11)


def test_tarea_con_responsable_y_fecha():
    propuesta = una("que Ana cocine mañana")

    assert propuesta.accion is Accion.AGREGAR_TAREA
    assert propuesta.responsable == "Ana"
    assert propuesta.nombre == "Cocinar"
    assert propuesta.fecha_limite == date(2026, 12, 9)


def test_asignar_responsable_en_la_misma_frase():
    propuesta = una("asignale a Ana comprar detergente")

    assert propuesta.responsable == "Ana"
    assert propuesta.nombre == "Comprar detergente"


def test_mover_comida_al_freezer():
    propuesta = una("pasá la leche al freezer")

    assert propuesta.accion is Accion.MOVER_COMIDA
    assert propuesta.nombre == "Leche"
    assert propuesta.desde is MedioConservacion.REFRIGERADA
    assert propuesta.hacia is MedioConservacion.CONGELADA


def test_mover_con_origen_y_destino_dichos():
    propuesta = una("pasá la leche de la heladera al freezer")

    assert propuesta.desde is MedioConservacion.REFRIGERADA
    assert propuesta.hacia is MedioConservacion.CONGELADA


def test_marcar_como_hecha():
    propuesta = una("terminé de lavar los platos")

    assert propuesta.accion is Accion.MARCAR_HECHA
    assert propuesta.nombre == "Lavar los platos"


def test_marcar_como_hecha_con_ya_hice():
    propuesta = una("ya hice las compras")

    assert propuesta.accion is Accion.MARCAR_HECHA
    assert propuesta.nombre == "Las compras"


def test_el_nombre_de_una_comida_es_suficiente_para_proponerla():
    propuesta = una("leche")

    assert propuesta.accion is Accion.AGREGAR_COMIDA
    assert propuesta.nombre == "Leche"
    assert propuesta.cantidad == 1


def test_varias_comidas_en_una_frase_van_al_lugar_de_cada_una():
    propuestas = interpretar(
        "agregar 2 manzanas, 3 peras en heladera y un ojo de bife al freezer", hoy=HOY
    )

    assert [(p.nombre, p.cantidad, p.medio) for p in propuestas] == [
        ("Manzanas", 2, MedioConservacion.REFRIGERADA),
        ("Peras", 3, MedioConservacion.REFRIGERADA),
        ("Ojo de bife", 1, MedioConservacion.CONGELADA),
    ]


def test_dictado_largo_con_comidas_y_tarea():
    propuestas = interpretar(
        "agregar 2 manzanas, 3 peras en heladera y un ojo de bife al freezer, "
        "tambien agrega la tarea de limpiar el quincho y asignasela a Ale",
        hoy=HOY,
    )

    assert [p.accion for p in propuestas] == [
        Accion.AGREGAR_COMIDA,
        Accion.AGREGAR_COMIDA,
        Accion.AGREGAR_COMIDA,
        Accion.AGREGAR_TAREA,
    ]
    tarea = propuestas[-1]
    assert tarea.nombre == "Limpiar el quincho"
    assert tarea.responsable == "Ale"


def test_agrega_la_tarea_de_es_una_tarea_aunque_el_verbo_sea_de_comida():
    propuesta = una("agrega la tarea de limpiar el quincho")

    assert propuesta.accion is Accion.AGREGAR_TAREA
    assert propuesta.nombre == "Limpiar el quincho"


def test_asignasela_tambien_asigna_el_responsable():
    propuesta = una("limpiar el quincho y asignasela a Ale")

    assert propuesta.accion is Accion.AGREGAR_TAREA
    assert propuesta.nombre == "Limpiar el quincho"
    assert propuesta.responsable == "Ale"


def test_comprar_para_alguien_asigna_el_responsable():
    propuesta = una("comprar leche para Ale")

    assert propuesta.nombre == "Comprar leche"
    assert propuesta.responsable == "Ale"


def test_para_un_articulo_no_convierte_la_comida_en_tarea():
    propuesta = una("agregá leche para el desayuno")

    assert propuesta.accion is Accion.AGREGAR_COMIDA
    assert propuesta.nombre == "Leche para el desayuno"
    assert propuesta.cantidad == 1


def test_dos_tareas_en_una_frase_quedan_separadas():
    propuestas = interpretar("que Ale limpie el quincho y que Ana lave los platos", hoy=HOY)

    assert [(p.nombre, p.responsable) for p in propuestas] == [
        ("Limpiar el quincho", "Ale"),
        ("Lavar los platos", "Ana"),
    ]


def test_una_frase_sin_comando_no_propone_nada():
    assert interpretar("hola, ¿cómo andás?", hoy=HOY) == []


def test_un_texto_vacio_no_propone_nada():
    assert interpretar("   ", hoy=HOY) == []
