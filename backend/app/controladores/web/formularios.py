"""Lectura de formularios y armado de objetos del dominio."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from enum import StrEnum

from app.controladores.web.comun import CANTIDAD_MAXIMA_EQUIPOS_NUEVOS
from app.controladores.web.presentacion import ETIQUETAS_MEDIO
from app.domain.aparato import Aparato
from app.domain.comidas import Comida, TipoComida, Unidad
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.fabrica import fabricar_comida
from app.domain.estado import Estado
from app.domain.fechas import parsear_fecha_iso
from app.domain.tareas import EstadoTarea, Persona


def cantidad_de_equipos(texto: str) -> int | None:
    """Lee cuántos equipos eligió el usuario; None si no es un número válido."""
    if not texto.strip():
        return None
    try:
        cantidad = int(texto)
    except ValueError:
        return None
    if 1 <= cantidad <= CANTIDAD_MAXIMA_EQUIPOS_NUEVOS:
        return cantidad
    return None


def bloques_hogar_nuevo(
    cantidad: int, datos: Mapping[str, object] | None = None
) -> list[dict[str, object]]:
    """Un bloque por equipo, con nombre ya pensado y los dos compartimientos."""
    return [
        {
            "indice": indice,
            "nombre": texto_del_formulario(datos, f"nombre_{indice}")
            or nombre_por_defecto(indice),
            "compartimiento": texto_del_formulario(datos, f"compartimiento_{indice}")
            or "ambos",
        }
        for indice in range(cantidad)
    ]


def nombre_por_defecto(indice: int) -> str:
    return "Heladera" if indice == 0 else f"Heladera {indice + 1}"


def texto_del_formulario(datos: Mapping[str, object] | None, clave: str) -> str:
    if datos is None:
        return ""
    return str(datos.get(clave, "")).strip()


def aparatos_del_formulario(datos: Mapping[str, object], cantidad: int) -> list[Aparato]:
    """Arma los equipos del hogar nuevo con lo que eligió el usuario."""
    aparatos = []
    for indice in range(cantidad):
        nombre = texto_del_formulario(datos, f"nombre_{indice}")
        if not nombre:
            nombre = nombre_por_defecto(indice)
        frio, freezer = compartimientos_desde_texto(
            texto_del_formulario(datos, f"compartimiento_{indice}") or "ambos"
        )
        aparatos.append(Aparato.crear(nombre, frio=frio, freezer=freezer))
    return aparatos


def compartimientos_desde_texto(texto: str) -> tuple[bool, bool]:
    """Traduce la opción elegida a qué compartimientos tiene el equipo."""
    if texto == "frio":
        return True, False
    if texto == "freezer":
        return False, True
    if texto == "ambos":
        return True, True
    raise ValueError("Elegí si el equipo tiene frío, freezer o los dos")


def comida_desde_valores(valores: dict[str, str]) -> Comida:
    """Arma la comida con los datos del formulario, sin mirar el hogar."""
    tipo = tipo_desde_texto(valores["tipo"])
    try:
        cantidad = int(valores["cantidad"])
    except ValueError as error:
        raise ValueError("La cantidad debe ser un número entero") from error

    return fabricar_comida(
        tipo,
        nombre=valores["nombre"],
        cantidad=cantidad,
        unidad=valor_desde_texto(Unidad, valores["unidad"], "Unidad"),
        fecha_vencimiento=fecha_desde_texto(valores["fecha_vencimiento"]),
        origen=valores["origen"] or None,
        temporada=valores["temporada"] or None,
    )


def comida_del_formulario(
    valores: dict[str, str], estado: Estado
) -> tuple[Comida, str, MedioConservacion]:
    comida = comida_desde_valores(valores)
    aparato_id, medio = lugar_del_formulario(estado, valores)
    return comida, aparato_id, medio


def lugar_del_formulario(
    estado: Estado, valores: dict[str, str]
) -> tuple[str, MedioConservacion]:
    """Lee «aparato:medio» del select o, si falta, el medio suelto de antes."""
    lugar = valores.get("lugar", "").strip()
    medio_texto = valores.get("medio", "").strip()
    aparato_id = ""
    if lugar:
        if ":" not in lugar:
            raise ValueError("Elegí dónde va la comida")
        aparato_id, medio_texto = lugar.split(":", 1)
    medio = medio_desde_texto(medio_texto)

    if not aparato_id:
        for aparato in estado.get_aparatos():
            if aparato.tiene(medio):
                return aparato.get_id(), medio
        raise ValueError(f"El hogar no tiene {ETIQUETAS_MEDIO[medio].lower()}")

    aparato = estado.get_aparato(aparato_id)
    if aparato is None:
        raise ValueError("Esa heladera o freezer ya no existe en el hogar")
    if not aparato.tiene(medio):
        raise ValueError(
            f"«{aparato.get_nombre()}» no tiene {ETIQUETAS_MEDIO[medio].lower()}"
        )
    return aparato_id, medio


# Qué campo del formulario marcó el error del servidor. El mensaje se muestra
# adentro del formulario y el foco va a ese campo, no al principio de la página.
def campo_de_error_comida(error: str | None) -> str | None:
    if not error:
        return None
    texto = error.lower()
    if "cantidad" in texto:
        return "cantidad"
    if "fecha" in texto:
        return "fecha_vencimiento"
    if "unidad" in texto:
        return "unidad"
    if "tipo" in texto:
        return "tipo"
    if "dónde" in texto or "heladera" in texto or "freezer" in texto or "compartimiento" in texto:
        return "lugar"
    return "nombre"


def campo_de_error_tarea(error: str | None) -> str | None:
    if not error:
        return None
    if "fecha" in error.lower():
        return "fecha_limite"
    return "nombre"


def valor_desde_texto[E: StrEnum](enum: type[E], texto: str, etiqueta: str) -> E:
    """Convierte el texto de un formulario al enum, o falla con ValueError."""
    try:
        return enum(texto)
    except ValueError as error:
        raise ValueError(f"{etiqueta} desconocido: {texto}") from error


def tipo_desde_texto(texto: str) -> TipoComida:
    return valor_desde_texto(TipoComida, texto, "Tipo de comida")


def medio_desde_texto(texto: str) -> MedioConservacion:
    return valor_desde_texto(MedioConservacion, texto, "Medio de conservación")


def estado_desde_texto(texto: str) -> EstadoTarea:
    return valor_desde_texto(EstadoTarea, texto, "Estado de tarea")


def persona_desde_texto(texto: str) -> Persona | None:
    """El responsable escrito en el formulario, o None si está vacío."""
    return Persona.crear(nombre=texto) if texto.strip() else None


def fecha_desde_texto(texto: str) -> date | None:
    return parsear_fecha_iso(
        texto, lambda _: ValueError("La fecha debe tener el formato AAAA-MM-DD")
    )
