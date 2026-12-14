"""Datos que la API y la web muestran al usuario.

No es el formato que se guarda: la persistencia tiene su propio mapper. Acá se
parte de los getters del dominio para que un cambio en el documento guardado no
cambie sin querer la respuesta pública.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from app.domain.comidas import Comida
from app.domain.comidas.catalogo import CAMPO_EXTRA_POR_TIPO
from app.domain.estado import Estado
from app.domain.medios import NOMBRE_CONTENEDOR_POR_MEDIO
from app.domain.tareas import Tarea
from app.voz.modelos import Propuesta

# La API mantiene su propia versión: no tiene por qué moverse con el formato
# interno que se guarda en JSON o Supabase.
VERSION_RESPUESTA = 2


def fecha_a_texto(fecha: date | None) -> str | None:
    return fecha.isoformat() if fecha is not None else None


def comida_a_datos(comida: Comida) -> dict[str, Any]:
    """Datos públicos de una comida, sin su contenedor."""
    datos: dict[str, Any] = {
        "nombre": comida.get_nombre(),
        "fecha_vencimiento": fecha_a_texto(comida.get_fecha_vencimiento()),
        "cantidad": comida.get_cantidad(),
        "unidad": comida.get_unidad().value,
        "tipo": comida.get_tipo().value,
        "fecha_es_estimada": comida.get_fecha_es_estimada(),
    }
    campo = CAMPO_EXTRA_POR_TIPO.get(comida.get_tipo())
    if campo is not None:
        datos[campo] = getattr(comida, f"get_{campo}")()
    return datos


def tarea_a_datos(tarea: Tarea) -> dict[str, Any]:
    """Datos públicos de una tarea (la persona queda como su nombre)."""
    responsable = tarea.get_responsable()
    return {
        "nombre": tarea.get_nombre(),
        "estado": tarea.get_estado().value,
        "responsable": responsable.get_nombre() if responsable is not None else None,
        "fecha_limite": fecha_a_texto(tarea.get_fecha_limite()),
    }


def estado_a_datos_por_medio(estado: Estado) -> dict[str, Any]:
    """Forma plana de la API: todas las comidas de cada medio."""
    datos: dict[str, Any] = {"version": VERSION_RESPUESTA}
    for medio, nombre in NOMBRE_CONTENEDOR_POR_MEDIO.items():
        datos[nombre] = [comida_a_datos(comida) for comida in estado.get_comidas(medio)]
    datos["tareas"] = [tarea_a_datos(tarea) for tarea in estado.tareas.get_tareas()]
    return datos


def propuesta_a_datos(propuesta: Propuesta) -> dict[str, Any]:
    """Una propuesta de voz, todavía sin ejecutar."""
    return {
        "accion": propuesta.accion.value,
        "nombre": propuesta.nombre,
        "cantidad": propuesta.cantidad,
        "medio": propuesta.medio.value if propuesta.medio is not None else None,
        "tipo": propuesta.tipo.value if propuesta.tipo is not None else None,
        "fecha_limite": (
            propuesta.fecha_limite.isoformat() if propuesta.fecha_limite else None
        ),
        "responsable": propuesta.responsable,
        "desde": propuesta.desde.value if propuesta.desde is not None else None,
        "hacia": propuesta.hacia.value if propuesta.hacia is not None else None,
        "avisos": list(propuesta.avisos),
    }
