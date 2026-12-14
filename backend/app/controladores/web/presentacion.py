"""Vistas HTML: traducen objetos del dominio a lo que usan las plantillas."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from app.controladores.presentacion import comida_a_datos, tarea_a_datos
from app.controladores.web.fechas_texto import fecha_limite_legible
from app.domain.comidas import Comida, TipoComida, Unidad
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.estado import Estado
from app.domain.tareas import DIAS_PARA_PROXIMAS, EstadoTarea, Persona, Tarea

ETIQUETAS_TIPO: dict[TipoComida, str] = {
    TipoComida.FRUTA: "Fruta",
    TipoComida.VERDURA: "Verdura",
    TipoComida.CARNE: "Carne",
    TipoComida.PESCADO: "Pescado",
    TipoComida.PASTA: "Pasta",
    TipoComida.LACTEO: "Lácteo",
    TipoComida.OTRO: "Otro",
}
ETIQUETAS_MEDIO: dict[MedioConservacion, str] = {
    MedioConservacion.REFRIGERADA: "Heladera",
    MedioConservacion.CONGELADA: "Freezer",
}
# Cómo se llama cada compartimiento dentro de un equipo.
ETIQUETAS_COMPARTIMIENTO: dict[MedioConservacion, str] = {
    MedioConservacion.REFRIGERADA: "Frío",
    MedioConservacion.CONGELADA: "Freezer",
}
COMPARTIMIENTOS_EQUIPO: list[dict[str, str]] = [
    {"value": "ambos", "label": "Frío y freezer"},
    {"value": "frio", "label": "Solo frío"},
    {"value": "freezer", "label": "Solo freezer"},
]
ETIQUETAS_UNIDAD: dict[Unidad, str] = {
    Unidad.UNIDADES: "Unidades",
    Unidad.GRAMOS: "Gramos",
}
ETIQUETAS_ESTADO: dict[EstadoTarea, str] = {
    EstadoTarea.PENDIENTE: "Pendiente",
    EstadoTarea.EN_CURSO: "En curso",
    EstadoTarea.HECHA: "Hecha",
}


def opciones_formulario[E: StrEnum](etiquetas: dict[E, str]) -> list[dict[str, str]]:
    """Opciones {value, label} para los <select> de los formularios."""
    return [
        {"value": valor.value, "label": etiqueta}
        for valor, etiqueta in etiquetas.items()
    ]


TIPOS_FORMULARIO = opciones_formulario(ETIQUETAS_TIPO)
UNIDADES_FORMULARIO = opciones_formulario(ETIQUETAS_UNIDAD)
# Cada columna del tablero. El orden es el de la vida de una tarea: se empieza,
# se hace y se termina. `detalle` solo ayuda a entender la columna.
COLUMNAS_TABLERO = [
    {
        "estado": EstadoTarea.PENDIENTE.value,
        "titulo": ETIQUETAS_ESTADO[EstadoTarea.PENDIENTE],
        "detalle": "Por empezar",
    },
    {
        "estado": EstadoTarea.EN_CURSO.value,
        "titulo": ETIQUETAS_ESTADO[EstadoTarea.EN_CURSO],
        "detalle": "Se está haciendo",
    },
    {
        "estado": EstadoTarea.HECHA.value,
        "titulo": ETIQUETAS_ESTADO[EstadoTarea.HECHA],
        "detalle": "Listo",
    },
]


def etiqueta_vencimiento(dias: int | None) -> dict[str, str]:
    """Texto y clase de la etiqueta que se muestra junto a la fecha."""
    if dias is None:
        return {"vencimiento_texto": "sin fecha", "vencimiento_clase": ""}
    if dias < 0:
        return {"vencimiento_texto": "Vencida", "vencimiento_clase": "etiqueta--vencida"}
    if dias == 0:
        return {"vencimiento_texto": "Vence hoy", "vencimiento_clase": "etiqueta--hoy"}
    if dias == 1:
        return {"vencimiento_texto": "Vence en 1 día", "vencimiento_clase": "etiqueta--proxima"}
    return {
        "vencimiento_texto": f"Vence en {dias} días",
        "vencimiento_clase": "etiqueta--proxima",
    }


def vista_comida(comida: Comida) -> dict[str, Any]:
    datos = comida_a_datos(comida)
    datos["tipo_texto"] = ETIQUETAS_TIPO[TipoComida(datos["tipo"])]
    datos["cantidad_texto"] = comida.get_unidad().texto(comida.get_cantidad())
    dias = comida.dias_para_vencer()
    datos.update(etiqueta_vencimiento(dias))
    # Buscar y filtrar en el navegador: la fila lleva todo lo que se consulta.
    datos["vencida"] = dias is not None and dias < 0
    datos["proxima"] = dias is not None and 0 <= dias <= DIAS_PARA_PROXIMAS
    datos["buscar"] = f"{datos['nombre']} {datos['tipo_texto']}".lower()
    return datos


def vista_tarea(tarea: Tarea) -> dict[str, Any]:
    datos = tarea_a_datos(tarea)
    dias = tarea.dias_para_vencer()
    datos["estado_texto"] = ETIQUETAS_ESTADO[EstadoTarea(datos["estado"])]
    datos["fecha_texto"] = fecha_limite_legible(tarea.get_fecha_limite())
    datos["fecha_clase"] = clase_de_fecha(dias, tarea.get_estado())
    datos["vencida"] = tarea.esta_vencida()
    datos["proxima"] = (
        dias is not None
        and 0 <= dias <= DIAS_PARA_PROXIMAS
        and tarea.get_estado() is not EstadoTarea.HECHA
    )
    datos["iniciales"] = iniciales(tarea.get_responsable())
    return datos


def iniciales(persona: Persona | None) -> str:
    """Una o dos letras para el avatar: "Ana" → "A", "Ana Paz" → "AP"."""
    if persona is None:
        return ""
    partes = persona.get_nombre().split()
    return "".join(parte[0] for parte in partes[:2]).upper()


def clase_de_fecha(dias: int | None, estado: EstadoTarea) -> str:
    """Color de la fecha: vencida, hoy o dentro de la semana."""
    if dias is None or estado is EstadoTarea.HECHA:
        return ""
    if dias < 0:
        return "fecha--vencida"
    if dias == 0:
        return "fecha--hoy"
    if dias <= DIAS_PARA_PROXIMAS:
        return "fecha--proxima"
    return ""


def lugares_formulario(estado: Estado) -> list[dict[str, str]]:
    """Opciones del select «¿Dónde?»: cada compartimiento de cada equipo."""
    return [
        {
            "value": f"{aparato.get_id()}:{medio.value}",
            "label": f"{aparato.get_nombre()} · {ETIQUETAS_COMPARTIMIENTO[medio]}",
        }
        for aparato in estado.get_aparatos()
        for medio in aparato.get_medios()
    ]


def valores_comida_vacios(
    estado: Estado, aparato_id: str | None = None
) -> dict[str, str]:
    """El formulario arranca en el equipo que se pidió, o en el primero."""
    lugares = lugares_formulario(estado)
    lugar = lugares[0]["value"]
    aparato = estado.get_aparato(aparato_id) if aparato_id else None
    if aparato is not None and aparato.get_medios():
        lugar = f"{aparato.get_id()}:{aparato.get_medios()[0].value}"
    return {
        "nombre": "",
        "cantidad": "1",
        "unidad": Unidad.UNIDADES.value,
        "tipo": TipoComida.OTRO.value,
        "lugar": lugar,
        "medio": "",
        "fecha_vencimiento": "",
        "origen": "",
        "temporada": "",
    }


def valores_tarea_vacios() -> dict[str, str]:
    return {"nombre": "", "responsable": "", "fecha_limite": ""}
