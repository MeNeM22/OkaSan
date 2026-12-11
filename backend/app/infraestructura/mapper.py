"""Traducción entre el dominio y los datos guardados en JSON.

El dominio no conoce este archivo: aquí solo se usan sus getters para escribir
y sus operaciones de creación/restauración para leer. El puntero `_contenedor`
de cada comida no se guarda: se reconstruye al cargar.

Los datos de la versión 1 tenían una sola heladera y un solo freezer, sin
nombre. Al cargarlos se convierten en un único aparato «Heladera» con los dos
compartimientos, así ningún hogar existente pierde comidas ni fechas.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from app.domain.aparato import Aparato
from app.domain.comidas import Comida, TipoComida, Unidad
from app.domain.comidas.catalogo import CAMPO_EXTRA_POR_TIPO, CLASES_POR_TIPO
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.contenedor_comida import ContenedorComida
from app.domain.errores import DominioError
from app.domain.fechas import parsear_fecha_iso
from app.domain.medios import NOMBRE_CONTENEDOR_POR_MEDIO
from app.domain.tareas import EstadoTarea, ListaDeTareas, Persona, Tarea
from app.estado import Estado
from app.infraestructura.errores import ErrorDeDatosGuardados

VERSION_FORMATO = 2
VERSION_UN_SOLO_ESPACIO = 1

# Los datos viejos no tenían id de aparato. Este es válido y estable: si el
# hogar se vuelve a guardar, el aparato migrado conserva su identidad.
ID_APARATO_HEREDADO = "00000000"
NOMBRE_APARATO_HEREDADO = "Heladera"


def _fecha_a_texto(fecha: date | None) -> str | None:
    return fecha.isoformat() if fecha is not None else None


def _texto_a_fecha(texto: str | None) -> date | None:
    if texto is None:
        return None
    if not isinstance(texto, str):
        raise ErrorDeDatosGuardados("La fecha guardada debe ser texto o null")
    return parsear_fecha_iso(
        texto, lambda valor: ErrorDeDatosGuardados(f"Fecha guardada inválida: {valor}")
    )


def _leer_campo(datos: dict[str, Any], nombre: str) -> Any:
    if nombre not in datos:
        raise ErrorDeDatosGuardados(f"Falta el campo '{nombre}'")
    return datos[nombre]


def _leer_texto(datos: dict[str, Any], nombre: str) -> str:
    valor = _leer_campo(datos, nombre)
    if not isinstance(valor, str):
        raise ErrorDeDatosGuardados(f"El campo '{nombre}' debe ser texto")
    return valor


def _leer_lista(datos: dict[str, Any], nombre: str) -> list[Any]:
    valor = _leer_campo(datos, nombre)
    if not isinstance(valor, list):
        raise ErrorDeDatosGuardados(f"El campo '{nombre}' debe ser una lista")
    return valor


def _leer_bool(datos: dict[str, Any], nombre: str, por_defecto: bool = False) -> bool:
    valor = datos.get(nombre, por_defecto)
    if not isinstance(valor, bool):
        raise ErrorDeDatosGuardados(f"El campo '{nombre}' debe ser verdadero o falso")
    return valor


def _leer_unidad(datos: dict[str, Any]) -> Unidad:
    """Lee la unidad; los datos viejos no la tienen y cuentan unidades."""
    valor = datos.get("unidad", Unidad.UNIDADES.value)
    if not isinstance(valor, str):
        raise ErrorDeDatosGuardados("El campo 'unidad' debe ser texto")
    try:
        return Unidad(valor)
    except ValueError as error:
        raise ErrorDeDatosGuardados(f"Unidad guardada desconocida: {valor}") from error


def comida_a_datos(comida: Comida) -> dict[str, Any]:
    """Convierte una comida en datos simples, sin incluir su contenedor."""
    datos: dict[str, Any] = {
        "nombre": comida.get_nombre(),
        "fecha_vencimiento": _fecha_a_texto(comida.get_fecha_vencimiento()),
        "cantidad": comida.get_cantidad(),
        "unidad": comida.get_unidad().value,
        "tipo": comida.get_tipo().value,
        "fecha_es_estimada": comida.get_fecha_es_estimada(),
    }
    campo = CAMPO_EXTRA_POR_TIPO.get(comida.get_tipo())
    if campo is not None:
        datos[campo] = getattr(comida, f"get_{campo}")()
    return datos


def datos_a_comida(datos: dict[str, Any]) -> Comida:
    """Reconstruye la subclase correcta según el tipo guardado."""
    if not isinstance(datos, dict):
        raise ErrorDeDatosGuardados("Cada comida guardada debe ser un objeto")

    tipo = TipoComida(_leer_texto(datos, "tipo"))
    clase = CLASES_POR_TIPO.get(tipo)
    if clase is None:
        raise ErrorDeDatosGuardados(f"No se puede reconstruir una comida de tipo '{tipo}'")

    valores = {
        "nombre": _leer_texto(datos, "nombre"),
        "fecha_vencimiento": _texto_a_fecha(_leer_campo(datos, "fecha_vencimiento")),
        "cantidad": _leer_campo(datos, "cantidad"),
        "unidad": _leer_unidad(datos),
        "fecha_es_estimada": _leer_bool(datos, "fecha_es_estimada"),
    }
    campo = CAMPO_EXTRA_POR_TIPO.get(tipo)
    if campo is not None:
        valores[campo] = datos.get(campo)
    return clase.restaurar(**valores)


def tarea_a_datos(tarea: Tarea) -> dict[str, Any]:
    """Convierte una tarea en datos simples (la persona queda como su nombre)."""
    responsable = tarea.get_responsable()
    return {
        "nombre": tarea.get_nombre(),
        "estado": tarea.get_estado().value,
        "responsable": responsable.get_nombre() if responsable is not None else None,
        "fecha_limite": _fecha_a_texto(tarea.get_fecha_limite()),
    }


def datos_a_tarea(datos: dict[str, Any]) -> Tarea:
    """Reconstruye una tarea, creando una Persona cuando tiene responsable."""
    if not isinstance(datos, dict):
        raise ErrorDeDatosGuardados("Cada tarea guardada debe ser un objeto")

    nombre_responsable = datos.get("responsable")
    responsable = None
    if nombre_responsable is not None:
        if not isinstance(nombre_responsable, str):
            raise ErrorDeDatosGuardados("El responsable guardado debe ser un nombre o null")
        responsable = Persona.crear(nombre=nombre_responsable)

    return Tarea.crear(
        nombre=_leer_texto(datos, "nombre"),
        estado=EstadoTarea(_leer_texto(datos, "estado")),
        responsable=responsable,
        fecha_limite=_texto_a_fecha(datos.get("fecha_limite")),
    )


def aparato_a_datos(aparato: Aparato) -> dict[str, Any]:
    """Convierte un aparato y sus compartimientos en datos simples."""
    datos: dict[str, Any] = {
        "id": aparato.get_id(),
        "nombre": aparato.get_nombre(),
    }
    for medio, contenedor in aparato.contenedores().items():
        datos[medio.value] = [comida_a_datos(comida) for comida in contenedor.get_comidas()]
    return datos


def estado_a_datos(estado: Estado) -> dict[str, Any]:
    """Convierte el estado completo en un diccionario listo para JSON."""
    return {
        "version": VERSION_FORMATO,
        "aparatos": [aparato_a_datos(aparato) for aparato in estado.get_aparatos()],
        "tareas": [tarea_a_datos(tarea) for tarea in estado.tareas.get_tareas()],
    }


def estado_a_datos_por_medio(estado: Estado) -> dict[str, Any]:
    """Forma plana de la API anterior: todas las comidas de cada medio.

    La API todavía no elige aparato. Esta vista junta los compartimientos de
    todos los aparatos para que ninguna comida quede fuera de la respuesta.
    """
    datos: dict[str, Any] = {"version": VERSION_FORMATO}
    for medio, nombre in NOMBRE_CONTENEDOR_POR_MEDIO.items():
        datos[nombre] = [comida_a_datos(comida) for comida in estado.get_comidas(medio)]
    datos["tareas"] = [tarea_a_datos(tarea) for tarea in estado.tareas.get_tareas()]
    return datos


def _cargar_comidas(
    comidas_guardadas: list[Any], destino: ContenedorComida
) -> None:
    """Restaura comidas y combina las que tienen el mismo nombre normalizado.

    Los datos guardados con la regla anterior podían tener dos filas que hoy
    se consideran la misma comida. Al cargarlas se suman sus cantidades para
    no perder unidades y se conserva la fecha de vencimiento más próxima.
    """
    for dato in comidas_guardadas:
        comida = datos_a_comida(dato)
        existente = destino.get_comida_por_nombre(comida.get_nombre())
        if existente is not None:
            existente.combinar_con(comida)
            continue
        destino.restaurar_comida(comida)


def _cargar_aparato(datos: dict[str, Any]) -> Aparato:
    """Reconstruye un aparato con los compartimientos que tenga guardados."""
    if not isinstance(datos, dict):
        raise ErrorDeDatosGuardados("Cada aparato guardado debe ser un objeto")
    nombre = _leer_texto(datos, "nombre")
    aparato_id = _leer_texto(datos, "id")
    medios = [
        medio
        for medio in MedioConservacion
        if isinstance(datos.get(medio.value), list)
    ]
    if not medios:
        raise ErrorDeDatosGuardados(f"El aparato '{nombre}' no tiene compartimientos")
    aparato = Aparato.crear(
        nombre,
        id=aparato_id,
        frio=MedioConservacion.REFRIGERADA in medios,
        freezer=MedioConservacion.CONGELADA in medios,
    )
    for medio in medios:
        _cargar_comidas(_leer_lista(datos, medio.value), aparato.get_contenedor(medio))
    return aparato


def _tareas_desde_datos(datos: dict[str, Any]) -> ListaDeTareas:
    tareas = ListaDeTareas()
    for dato in _leer_lista(datos, "tareas"):
        tareas.agregar_tarea(datos_a_tarea(dato))
    return tareas


def _estado_de_version_uno(datos: dict[str, Any]) -> Estado:
    """Los datos viejos: una heladera y un freezer sin nombre."""
    aparato = Aparato.crear(
        NOMBRE_APARATO_HEREDADO, id=ID_APARATO_HEREDADO
    )
    _cargar_comidas(
        _leer_lista(datos, "heladera"),
        aparato.get_contenedor(MedioConservacion.REFRIGERADA),
    )
    _cargar_comidas(
        _leer_lista(datos, "freezer"),
        aparato.get_contenedor(MedioConservacion.CONGELADA),
    )
    return Estado(aparatos=[aparato], tareas=_tareas_desde_datos(datos))


def datos_a_estado(datos: dict[str, Any]) -> Estado:
    """Reconstruye el estado completo respetando las fechas guardadas."""
    if not isinstance(datos, dict):
        raise ErrorDeDatosGuardados("Los datos guardados deben ser un objeto")

    version = _leer_campo(datos, "version")
    try:
        if version == VERSION_UN_SOLO_ESPACIO:
            return _estado_de_version_uno(datos)
        if version != VERSION_FORMATO:
            raise ErrorDeDatosGuardados(
                f"Versión de datos {version!r}, se esperaba {VERSION_FORMATO}"
            )
        aparatos = [_cargar_aparato(dato) for dato in _leer_lista(datos, "aparatos")]
        return Estado(aparatos=aparatos, tareas=_tareas_desde_datos(datos))
    except ErrorDeDatosGuardados:
        raise
    except (DominioError, KeyError, TypeError, ValueError) as exc:
        raise ErrorDeDatosGuardados(f"Datos guardados inválidos: {exc}") from exc
