"""Convierte una frase dictada en propuestas para OkaSan.

El parser solo propone: no toca el servicio ni guarda nada. Reconoce las
acciones que ya existen (agregar comida, agregar tarea, mover y marcar hecha),
reutiliza el vocabulario y las fechas, y deja el nombre tal como se dijo, con
sus acentos, para que la vista previa se lea como algo escrito por una persona.
"""

from __future__ import annotations

import re
from datetime import date

from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida
from app.domain.medios import MEDIO_OPUESTO
from app.voz.fechas import separar_fecha
from app.voz.modelos import Accion, Propuesta
from app.voz.vocabulario import (
    FRACCIONES,
    es_numero,
    limpiar,
    medio_de,
    normalizar,
    numero_de,
    palabras,
    tipo_de_alimento,
)

STOPWORDS = frozenset(
    {
        "a",
        "al",
        "con",
        "de",
        "del",
        "el",
        "en",
        "la",
        "las",
        "le",
        "lo",
        "los",
        "mi",
        "para",
        "por",
        "que",
        "se",
        "su",
        "tu",
        "un",
        "una",
        "unos",
        "unas",
        "y",
    }
)

VERBOS_DE_COMIDA = frozenset(
    {
        "agrega",
        "agregar",
        "agregale",
        "agregarle",
        "anota",
        "anotar",
        "apunta",
        "apuntar",
        "carga",
        "cargar",
        "cargale",
        "guarda",
        "guardar",
        "guardale",
        "mete",
        "meter",
        "metele",
        "pon",
        "pone",
        "poner",
        "ponle",
        "suma",
        "sumale",
        "sumar",
    }
)

VERBOS_DE_MOVER = frozenset(
    {
        "cambia",
        "cambiar",
        "move",
        "mover",
        "mueve",
        "pasa",
        "pasala",
        "pasalo",
        "pasar",
        "traslada",
        "trasladar",
    }
)

VERBOS_DE_TAREA = frozenset(
    {
        "arregla",
        "arreglar",
        "aspira",
        "aspirar",
        "barre",
        "barrer",
        "busca",
        "buscar",
        "cocina",
        "cocinar",
        "cocine",
        "compra",
        "comprar",
        "comprale",
        "da",
        "dar",
        "estudia",
        "estudiar",
        "hace",
        "hacer",
        "lava",
        "lavar",
        "lave",
        "limpia",
        "limpiar",
        "limpie",
        "lleva",
        "llevar",
        "llama",
        "llamar",
        "ordena",
        "ordenar",
        "paga",
        "pagar",
        "pasear",
        "pasea",
        "plancha",
        "planchar",
        "prepara",
        "preparar",
        "regar",
        "riega",
        "saca",
        "sacar",
        "tira",
        "tirar",
    }
)

VERBOS_DE_HECHA = frozenset(
    {"complete", "completar", "hice", "marca", "marcar", "termine", "terminar"}
)

VERBOS = VERBOS_DE_COMIDA | VERBOS_DE_MOVER | VERBOS_DE_TAREA | VERBOS_DE_HECHA
INFINITIVOS = frozenset(verbo for verbo in VERBOS if verbo.endswith("r"))

SEPARADOR_DE_ITEMS = re.compile(r"\s*(?:,| y )\s*")
LETRAS = re.compile(r"[0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+")

AVISO_HELADERA = "Asumí la heladera: no dijiste dónde guardarla."
AVISO_FRACCION = "No puedo guardar medio kilo; anoté 1 unidad."


def interpretar(texto: str, *, hoy: date) -> list[Propuesta]:
    """Devuelve las propuestas que salen de la frase, sin guardar nada."""
    limpio = limpiar(texto)
    if not limpio:
        return []

    originales = _palabras_originales(texto)
    tokens = limpio.split()

    if (hecha := _como_hecha(tokens, originales)) is not None:
        return [hecha]

    verbo, resto_tokens = _separar_verbo_inicial(tokens)
    resto = " ".join(resto_tokens)
    medios = _medios_en(resto)
    resto = _sin_medios(resto)
    fecha, resto = separar_fecha(resto, hoy)

    if verbo in VERBOS_DE_MOVER and medios:
        return _como_mover(resto, medios, fecha, originales)

    if _es_comida(verbo, resto, medios):
        return _como_comidas(resto, medios, fecha, originales)

    return _como_tareas(verbo, resto, fecha, originales)


def _palabras_originales(texto: str) -> list[str]:
    """Las palabras tal como se dijeron, en minúsculas y sin signos."""
    return LETRAS.findall(texto.lower())


def _separar_verbo_inicial(tokens: list[str]) -> tuple[str | None, list[str]]:
    if tokens and tokens[0] in VERBOS:
        return tokens[0], tokens[1:]
    return None, tokens


def _infinitivo(palabra: str) -> str:
    """Lleva un imperativo a infinitivo cuando el verbo es conocido."""
    if len(palabra) < 2:
        return palabra
    raiz = palabra[:-1]
    for candidato in (palabra + "r", raiz + "ar", raiz + "er", raiz + "ir"):
        if candidato in INFINITIVOS:
            return candidato
    return palabra


def _medios_en(texto: str) -> list[MedioConservacion]:
    """Los medios nombrados en el texto, en orden y sin repetir."""
    encontrados: list[MedioConservacion] = []
    for token in palabras(texto):
        medio = medio_de(token)
        if medio is not None and medio not in encontrados:
            encontrados.append(medio)
    return encontrados


def _sin_medios(texto: str) -> str:
    return " ".join(token for token in texto.split() if medio_de(token) is None)


def _es_comida(verbo: str | None, resto: str, medios: list[MedioConservacion]) -> bool:
    if verbo in VERBOS_DE_COMIDA:
        return True
    if verbo is not None:
        return False
    return bool(medios) or tipo_de_alimento(resto) is not None


def _items(resto: str) -> list[str]:
    """Separa dos cosas dichas juntas cuando al menos una trae cantidad."""
    partes = [parte for parte in SEPARADOR_DE_ITEMS.split(resto) if parte]
    if len(partes) < 2:
        return [resto]
    if not any(es_numero(parte.split()[0]) for parte in partes[1:]):
        return [resto]
    return partes


def _como_comidas(
    resto: str,
    medios: list[MedioConservacion],
    fecha: date | None,
    originales: list[str],
) -> list[Propuesta]:
    medio = medios[-1] if medios else MedioConservacion.REFRIGERADA
    avisos_base = () if medios else (AVISO_HELADERA,)
    propuestas = []
    for item in _items(resto):
        cantidad, tokens, avisos = _separar_cantidad(item.split())
        nombre = _nombre(tokens, originales, quitar_inicio=True)
        if not nombre:
            continue
        propuestas.append(
            Propuesta(
                accion=Accion.AGREGAR_COMIDA,
                nombre=nombre,
                cantidad=cantidad,
                medio=medio,
                tipo=tipo_de_alimento(nombre) or TipoComida.OTRO,
                fecha_limite=fecha,
                avisos=avisos_base + tuple(avisos),
            )
        )
    return propuestas


def _separar_cantidad(tokens: list[str]) -> tuple[int, list[str], list[str]]:
    if not tokens:
        return 1, [], []
    primero = tokens[0]
    if primero in FRACCIONES:
        return 1, tokens[1:], [AVISO_FRACCION]
    numero = numero_de(primero)
    if numero is None:
        return 1, tokens, []
    if numero > 0:
        return numero, tokens[1:], []
    return 1, tokens[1:], [AVISO_FRACCION]


def _como_mover(
    resto: str,
    medios: list[MedioConservacion],
    fecha: date | None,
    originales: list[str],
) -> list[Propuesta]:
    if len(medios) >= 2:
        desde, hacia = medios[0], medios[1]
    else:
        hacia = medios[0]
        desde = MEDIO_OPUESTO[hacia]

    nombre = _nombre(resto.split(), originales, quitar_inicio=True)
    if not nombre:
        return []
    return [
        Propuesta(
            accion=Accion.MOVER_COMIDA,
            nombre=nombre,
            desde=desde,
            hacia=hacia,
            fecha_limite=fecha,
        )
    ]


def _como_hecha(tokens: list[str], originales: list[str]) -> Propuesta | None:
    sin_ya = tokens[1:] if tokens and tokens[0] == "ya" else tokens
    if not sin_ya or sin_ya[0] not in VERBOS_DE_HECHA:
        return None
    resto = sin_ya[1:]
    if resto and resto[0] == "de":
        resto = resto[1:]
    nombre = _nombre(resto, originales, quitar_inicio=False)
    if not nombre:
        return None
    return Propuesta(accion=Accion.MARCAR_HECHA, nombre=nombre)


def _como_tareas(
    verbo: str | None,
    resto: str,
    fecha: date | None,
    originales: list[str],
) -> list[Propuesta]:
    responsable, tokens = _separar_responsable(resto.split())
    if verbo is not None:
        tokens = [_infinitivo(verbo), *tokens]
    elif tokens:
        tokens[0] = _infinitivo(tokens[0])

    nombre = _nombre(tokens, originales, quitar_inicio=False)
    if not nombre:
        return []
    if verbo is None and fecha is None and responsable is None:
        return []
    return [
        Propuesta(
            accion=Accion.AGREGAR_TAREA,
            nombre=nombre,
            fecha_limite=fecha,
            responsable=responsable,
        )
    ]


def _separar_responsable(tokens: list[str]) -> tuple[str | None, list[str]]:
    """Saca el responsable de frases como "que Ana cocine" o "asignale a Ana"."""
    if len(tokens) >= 3 and tokens[0] == "que":
        candidato = tokens[1]
        if candidato not in STOPWORDS and candidato not in VERBOS:
            return _capitalizar(candidato), tokens[2:]

    for marca in ("asignale", "asignarle", "asignar", "asigna"):
        if marca not in tokens:
            continue
        posicion = tokens.index(marca) + 1
        if posicion < len(tokens) and tokens[posicion] == "a":
            posicion += 1
        if posicion < len(tokens) and tokens[posicion] not in STOPWORDS:
            resto = tokens[: tokens.index(marca)] + tokens[posicion + 1 :]
            return _capitalizar(tokens[posicion]), resto

    return None, tokens


def _nombre(tokens: list[str], originales: list[str], *, quitar_inicio: bool) -> str:
    """Arma el nombre con las palabras originales, sin repetir ni adivinar."""
    limpios = _sin_stopwords_en_extremos(tokens, quitar_inicio=quitar_inicio)
    if not limpios:
        return ""
    con_acentos = _restaurar(limpios, originales)
    return _capitalizar(" ".join(con_acentos))


def _sin_stopwords_en_extremos(tokens: list[str], *, quitar_inicio: bool) -> list[str]:
    inicio = 0
    fin = len(tokens)
    if quitar_inicio:
        while inicio < fin and tokens[inicio] in STOPWORDS:
            inicio += 1
    while fin > inicio and tokens[fin - 1] in STOPWORDS:
        fin -= 1
    return tokens[inicio:fin]


def _restaurar(tokens: list[str], originales: list[str]) -> list[str]:
    """Devuelve las palabras tal como se dijeron, con sus acentos.

    El parser trabaja sobre el texto normalizado; acá se busca cada palabra en
    el texto original respetando el orden, para que el nombre se lea bien.
    """
    restauradas: list[str] = []
    desde = 0
    for token in tokens:
        objetivo = normalizar(token)
        for posicion in range(desde, len(originales)):
            if normalizar(originales[posicion]) == objetivo:
                restauradas.append(originales[posicion])
                desde = posicion + 1
                break
        else:
            restauradas.append(token)
    return restauradas


def _capitalizar(texto: str) -> str:
    return texto[:1].upper() + texto[1:]
