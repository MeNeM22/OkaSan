"""Convierte una frase dictada en propuestas para OkaSan.

El parser solo propone: no toca el servicio ni guarda nada. Reconoce las
acciones que ya existen (agregar comida, agregar tarea, mover y marcar hecha),
reutiliza el vocabulario y las fechas, y deja el nombre tal como se dijo, con
sus acentos, para que la vista previa se lea como algo escrito por una persona.

Una frase puede traer varias cosas: «2 manzanas, 3 peras en heladera y un ojo de
bife al freezer, también agregá la tarea de limpiar el quincho y asignasela a
Ale». Por eso primero se corta el dictado en comandos y después cada comando se
interpreta por separado, con su propio medio y su propia fecha.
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
        "acordate",
        "acordar",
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
        "comprame",
        "compraba",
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
        "recorda",
        "recordar",
        "recuerda",
        "recuerdame",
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

# Palabras que avisan que lo que sigue es una tarea, aunque el verbo sea uno de
# comida: «agregá la tarea de limpiar el quincho».
MARCAS_DE_TAREA = frozenset({"tarea", "tareas", "pendiente", "pendientes", "recordatorio"})

# Formas de decir quién se encarga: «asignale a Ale», «asignasela a Ale»,
# «para Ale».
MARCAS_DE_RESPONSABLE = (
    "asignasela",
    "asignaselo",
    "asignaselas",
    "asignamelas",
    "asignamela",
    "asignale",
    "asignarle",
    "asigna",
    "asignar",
    "para",
)

# Corta el dictado en comandos: comas, punto y coma y los conectores que
# separan una acción de otra. La «y» de «manzanas y peras» también corta: cada
# trozo se vuelve un ítem, no una acción nueva.
SEPARADOR_DE_COMANDOS = re.compile(
    r"[,;]+"
    r"|(?:\s|^)y(?:\s|$)"
    r"|(?:\s|^)(?:tambi[eé]n|adem[aá]s|luego|despu[eé]s|entonces)(?:\s|$)",
    re.IGNORECASE,
)

LETRAS = re.compile(r"[0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+")

AVISO_HELADERA = "Asumí la heladera: no dijiste dónde guardarla."
AVISO_FRACCION = "No puedo guardar medio kilo; anoté 1 unidad."


def interpretar(texto: str, *, hoy: date) -> list[Propuesta]:
    """Devuelve las propuestas que salen de la frase, sin guardar nada."""
    limpio = limpiar(texto)
    if not limpio:
        return []

    originales = _palabras_originales(texto)
    propuestas: list[Propuesta] = []
    for fragmentos in _comandos(texto):
        propuestas.extend(_procesar(fragmentos, hoy, originales))
    return propuestas


def _palabras_originales(texto: str) -> list[str]:
    """Las palabras tal como se dijeron, en minúsculas y sin signos."""
    return LETRAS.findall(texto.lower())


def _comandos(texto: str) -> list[list[str]]:
    """Corta el dictado en comandos, cada uno con sus trozos ya normalizados.

    Un trozo abre un comando nuevo solo si empieza con un verbo (o con «que»).
    Lo demás continúa el comando anterior, así «2 peras en heladera» sigue
    perteneciendo a la misma frase que «agregá 2 manzanas».
    """
    comandos: list[list[str]] = []
    for parte in SEPARADOR_DE_COMANDOS.split(texto):
        fragmento = limpiar(parte or "")
        if not fragmento:
            continue
        if comandos and not _arranca_comando(fragmento):
            comandos[-1].append(fragmento)
        else:
            comandos.append([fragmento])
    return comandos


def _arranca_comando(fragmento: str) -> bool:
    primera = fragmento.split()[0]
    return primera in VERBOS or primera == "que" or primera in MARCAS_DE_TAREA


def _procesar(fragmentos: list[str], hoy: date, originales: list[str]) -> list[Propuesta]:
    """Interpreta un comando completo del dictado."""
    fragmentos = list(fragmentos)

    if (hecha := _como_hecha(fragmentos, originales)) is not None:
        return [hecha]

    verbo = _sacar_verbo_inicial(fragmentos)

    fecha = None
    resto: list[str] = []
    for fragmento in fragmentos:
        encontrada, sin_fecha = separar_fecha(fragmento, hoy)
        if encontrada is not None:
            fecha = encontrada
        if sin_fecha:
            resto.append(sin_fecha)
    if not resto:
        return []

    if _menciona_tarea(resto):
        return _como_tareas(verbo, resto, fecha, originales)

    texto = " ".join(resto)
    if verbo in VERBOS_DE_MOVER:
        return _como_mover(texto, fecha, originales)
    if verbo in VERBOS_DE_TAREA:
        return _como_tareas(verbo, resto, fecha, originales)
    if _es_comida(verbo, texto):
        return _como_comidas(resto, fecha, originales)
    return _como_tareas(verbo, resto, fecha, originales)


def _sacar_verbo_inicial(fragmentos: list[str]) -> str | None:
    """Saca el verbo que abre el comando, si es uno conocido."""
    tokens = fragmentos[0].split()
    if not tokens or tokens[0] not in VERBOS:
        return None
    verbo = tokens.pop(0)
    fragmentos[0] = " ".join(tokens)
    if not fragmentos[0]:
        fragmentos.pop(0)
    return verbo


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


def _menciona_tarea(fragmentos: list[str]) -> bool:
    """Indica si la frase habla de una tarea aunque el verbo sea de comida."""
    tokens = " ".join(fragmentos).split()
    if tokens and tokens[0] == "que":
        return True
    if any(token in MARCAS_DE_TAREA for token in tokens):
        return True
    # «para» también aparece en comidas («leche para el desayuno»): solo cuenta
    # cuando de verdad nombra a alguien, no cuando le sigue un artículo.
    return _separar_responsable(tokens)[0] is not None


def _es_comida(verbo: str | None, texto: str) -> bool:
    if verbo in VERBOS_DE_COMIDA:
        return True
    if verbo is not None:
        return False
    return bool(_medios_en(texto)) or tipo_de_alimento(texto) is not None


def _items(fragmentos: list[str]) -> list[str]:
    """Arma los ítems de comida: cada trozo con cantidad propia abre uno nuevo.

    Un trozo sin cantidad («leche y pan») se suma al ítem anterior, así se
    mantiene el nombre que la persona dijo.
    """
    items: list[str] = []
    for fragmento in fragmentos:
        tokens = fragmento.split()
        if not tokens:
            continue
        if items and not es_numero(tokens[0]) and not _medios_en(fragmento):
            items[-1] = f"{items[-1]} y {fragmento}"
        else:
            items.append(fragmento)
    return items


def _como_comidas(
    fragmentos: list[str],
    fecha: date | None,
    originales: list[str],
) -> list[Propuesta]:
    """Cada comida va al medio que se dijo junto a ella, no al último de todos."""
    base = None
    for fragmento in fragmentos:
        medios = _medios_en(fragmento)
        if medios:
            base = medios[0]
            break

    propuestas = []
    for item in _items(fragmentos):
        medios = _medios_en(item)
        medio = medios[-1] if medios else base
        tokens = [token for token in item.split() if medio_de(token) is None]
        cantidad, tokens, avisos = _separar_cantidad(tokens)
        nombre = _nombre(tokens, originales, quitar_inicio=True)
        if not nombre:
            continue
        propuestas.append(
            Propuesta(
                accion=Accion.AGREGAR_COMIDA,
                nombre=nombre,
                cantidad=cantidad,
                medio=medio or MedioConservacion.REFRIGERADA,
                tipo=tipo_de_alimento(nombre) or TipoComida.OTRO,
                fecha_limite=fecha,
                avisos=(() if medio else (AVISO_HELADERA,)) + tuple(avisos),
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


def _como_mover(texto: str, fecha: date | None, originales: list[str]) -> list[Propuesta]:
    medios = _medios_en(texto)
    if len(medios) >= 2:
        desde, hacia = medios[0], medios[1]
    elif medios:
        hacia = medios[0]
        desde = MEDIO_OPUESTO[hacia]
    else:
        return []

    tokens = [token for token in texto.split() if medio_de(token) is None]
    nombre = _nombre(tokens, originales, quitar_inicio=True)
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


def _como_hecha(fragmentos: list[str], originales: list[str]) -> Propuesta | None:
    tokens = fragmentos[0].split()
    sin_ya = tokens[1:] if tokens and tokens[0] == "ya" else tokens
    if not sin_ya or sin_ya[0] not in VERBOS_DE_HECHA:
        return None
    resto = sin_ya[1:]
    if resto and resto[0] == "de":
        resto = resto[1:]
    resto = resto + [token for fragmento in fragmentos[1:] for token in fragmento.split()]
    nombre = _nombre(resto, originales, quitar_inicio=False)
    if not nombre:
        return None
    return Propuesta(accion=Accion.MARCAR_HECHA, nombre=nombre)


def _como_tareas(
    verbo: str | None,
    fragmentos: list[str],
    fecha: date | None,
    originales: list[str],
) -> list[Propuesta]:
    responsable = None
    limpios: list[str] = []
    for fragmento in fragmentos:
        fragmento = _sin_marca_de_tarea(fragmento)
        if not fragmento:
            continue
        encontrado, tokens = _separar_responsable(fragmento.split())
        if encontrado is not None:
            responsable = encontrado
        if tokens:
            limpios.append(" ".join(tokens))
    if not limpios:
        return []

    tokens = limpios[0].split()
    if verbo is None:
        tokens[0] = _infinitivo(tokens[0])
    elif tokens[0] not in VERBOS:
        tokens = [_infinitivo(verbo), *tokens]

    texto = " y ".join([" ".join(tokens), *limpios[1:]])
    nombre = _nombre(texto.split(), originales, quitar_inicio=False)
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


def _sin_marca_de_tarea(fragmento: str) -> str:
    """Saca «la tarea de» y deja lo que hay que hacer."""
    tokens = fragmento.split()
    if not any(token in MARCAS_DE_TAREA for token in tokens):
        return fragmento

    limpios: list[str] = []
    saltear_de = False
    for token in tokens:
        if token in MARCAS_DE_TAREA:
            saltear_de = True
            continue
        if saltear_de and token == "de":
            saltear_de = False
            continue
        saltear_de = False
        limpios.append(token)
    while limpios and limpios[0] in STOPWORDS:
        limpios.pop(0)
    return " ".join(limpios)


def _separar_responsable(tokens: list[str]) -> tuple[str | None, list[str]]:
    """Saca el responsable de frases como "que Ana cocine" o "asignasela a Ana".

    Una marca solo asigna cuando después viene un nombre: en «para el
    desayuno» el artículo deja la frase como estaba.
    """
    if len(tokens) >= 3 and tokens[0] == "que":
        candidato = tokens[1]
        if candidato not in STOPWORDS and candidato not in VERBOS:
            return _capitalizar(candidato), tokens[2:]

    for marca in MARCAS_DE_RESPONSABLE:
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
