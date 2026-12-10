"""Interpretación del dictado con un modelo de lenguaje (opcional).

La web manda la frase, el modelo devuelve las propuestas y la persona las
confirma como siempre: acá tampoco se guarda nada. Si no hay clave o el pedido
falla, devuelve `None` y el adaptador HTTP usa el intérprete de reglas.

Pensado para el plan gratis de Groq: no pide tarjeta y alcanza para una casa.
Se puede apuntar a otro proveedor compatible con OpenAI con `VOZ_IA_URL` y
`VOZ_IA_MODELO`. La clave vive solo en el servidor.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
import urllib.error
import urllib.request
from datetime import date
from typing import Any

from app.calendario import DIAS_SEMANA
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.comidas.tipo_comida import TipoComida
from app.domain.medios import MEDIO_OPUESTO
from app.voz.modelos import Accion, Propuesta
from app.voz.parser import AVISO_FRACCION, AVISO_HELADERA

VARIABLE_CLAVE = "VOZ_IA_CLAVE"
VARIABLE_URL = "VOZ_IA_URL"
VARIABLE_MODELO = "VOZ_IA_MODELO"

URL_POR_DEFECTO = "https://api.groq.com/openai/v1/chat/completions"
MODELO_POR_DEFECTO = "openai/gpt-oss-20b"
ESPERA_EN_SEGUNDOS = 8
MAXIMO_DE_PROPUESTAS = 20
AGENTE = "OkaSan/1.0"
# El pedido siempre es el mismo: sin azar y con lugar para una respuesta corta.
TEMPERATURA = 0
MAXIMO_DE_TOKENS = 800

# Cuando el plan gratis se queda sin cupo, el dictado sigue con las reglas, que
# entienden menos frases raras. La persona tiene que saber que pasó.
MOTIVO_CUOTA = "cuota"
MOTIVO_ERROR = "error"
AVISO_CUOTA = (
    "El modelo gratuito llegó a su límite de uso por ahora. "
    "Entendí la frase con las reglas: revisá las propuestas antes de confirmar."
)

INSTRUCCIONES = """\
Sos el intérprete de OkaSan, una app de casa para guardar comida y tareas.
Recibís una frase dictada en español y la convertís en propuestas.
Respondé solo con un objeto JSON válido, sin texto extra.

Hoy es {hoy} ({dia}).

Formato: {"propuestas": [ ... ]}

Cada propuesta tiene "accion" y "nombre", y solo los campos de su acción:
- agregar_comida: "cantidad" (entero mayor a 0), "medio" ("refrigerada" o "congelada"),
  "tipo" ("carne", "pescado", "pasta", "lacteo", "fruta", "verdura" u "otro")
  y "fecha_limite" (fecha ISO o null).
- agregar_tarea: "fecha_limite" (fecha ISO o null) y "responsable" (nombre o null).
- mover_comida: "desde" y "hacia" ("refrigerada" o "congelada").
- marcar_hecha: solo "nombre".

Reglas:
- Separá cada cosa en su propia propuesta. Una frase puede traer varias comidas y tareas.
- Si una comida no dice dónde se guarda, usá "refrigerada".
- Si pide media o una fracción, poné cantidad 1.
- "para" seguido de una persona es el responsable de la tarea. En una comida,
  "para el desayuno" es parte del nombre.
- Resolvé "mañana", "el viernes", "en tres días" a una fecha ISO desde hoy.
- Los nombres salen solo de la frase. El ejemplo muestra el formato: no copies sus
  nombres ni sus datos.
- No inventes datos ni propuestas que no estén en la frase. No repitas propuestas.
- Escribí el nombre con mayúscula inicial y con los acentos que dijo la persona.
- Si la frase no pide nada claro, devolvé {"propuestas": []}.

Ejemplo de frase: "agregar 2 arroces y 3 lentejas en heladera, un pollo al freezer,
también agrega la tarea de limpiar el quincho y asignasela a Ale"
Ejemplo de respuesta:
{"propuestas": [
  {"accion": "agregar_comida", "nombre": "Arroz", "cantidad": 2, "medio": "refrigerada", "tipo": "otro", "fecha_limite": null},
  {"accion": "agregar_comida", "nombre": "Lentejas", "cantidad": 3, "medio": "refrigerada", "tipo": "otro", "fecha_limite": null},
  {"accion": "agregar_comida", "nombre": "Pollo", "cantidad": 1, "medio": "congelada", "tipo": "carne", "fecha_limite": null},
  {"accion": "agregar_tarea", "nombre": "Limpiar el quincho", "fecha_limite": null, "responsable": "Ale"}
]}
"""

FRACCIONES_DE_TEXTO = ("medio", "media", "1/2", "1/4", "0.5", "0,5", "cuarto", "tercio")

MEDIOS = {
    "refrigerada": MedioConservacion.REFRIGERADA,
    "heladera": MedioConservacion.REFRIGERADA,
    "congelada": MedioConservacion.CONGELADA,
    "freezer": MedioConservacion.CONGELADA,
}


def interpretar(
    texto: str, *, hoy: date
) -> tuple[list[Propuesta] | None, str | None]:
    """Pide las propuestas al modelo y cuenta por qué falló, si falló.

    El motivo solo se usa cuando la falla es de cupo: ahí el dictado sigue con
    las reglas y conviene avisarle a la persona que el modelo gratis se quedó
    sin cupo. Nunca levanta la excepción: el adaptador HTTP prefiere las reglas
    antes que romper el dictado por un problema de red, cuota o formato.
    """
    clave = os.getenv(VARIABLE_CLAVE)
    if not clave or not texto.strip():
        return None, None

    try:
        contenido = _pedir(clave, _mensajes(texto, hoy))
        return _propuestas(contenido, hoy, texto), None
    except urllib.error.HTTPError as error:
        # Groq responde 429 cuando se acaba el cupo gratis del minuto o del día.
        return None, MOTIVO_CUOTA if error.code == 429 else MOTIVO_ERROR
    except Exception:  # noqa: BLE001 - cualquier falla vuelve a las reglas
        return None, MOTIVO_ERROR


def interpretar_con_ia(texto: str, *, hoy: date) -> list[Propuesta] | None:
    """Las propuestas del modelo, o `None` para que sigan las reglas."""
    return interpretar(texto, hoy=hoy)[0]


def _mensajes(texto: str, hoy: date) -> list[dict[str, str]]:
    sistema = INSTRUCCIONES.replace("{hoy}", hoy.isoformat()).replace(
        "{dia}", DIAS_SEMANA[hoy.weekday()]
    )
    return [
        {"role": "system", "content": sistema},
        {"role": "user", "content": texto.strip()},
    ]


def _pedir(clave: str, mensajes: list[dict[str, str]]) -> str:
    """Hace el pedido HTTP y devuelve el texto que escribió el modelo."""
    datos = json.dumps(
        {
            "model": os.getenv(VARIABLE_MODELO, MODELO_POR_DEFECTO),
            "messages": mensajes,
            "temperature": TEMPERATURA,
            "max_tokens": MAXIMO_DE_TOKENS,
            "response_format": {"type": "json_object"},
        }
    ).encode("utf-8")
    pedido = urllib.request.Request(
        os.getenv(VARIABLE_URL, URL_POR_DEFECTO),
        data=datos,
        method="POST",
        headers={
            "Authorization": f"Bearer {clave}",
            "Content-Type": "application/json",
            # Cloudflare de Groq bloquea el agente por defecto de urllib (403).
            "User-Agent": AGENTE,
        },
    )
    with urllib.request.urlopen(pedido, timeout=ESPERA_EN_SEGUNDOS) as respuesta:
        cuerpo = json.load(respuesta)

    contenido = cuerpo["choices"][0]["message"]["content"]
    if not isinstance(contenido, str):
        raise TypeError("La respuesta del modelo no trae texto")
    return contenido


def _propuestas(contenido: str, hoy: date, texto: str) -> list[Propuesta] | None:
    """Convierte el JSON del modelo en propuestas válidas, sin confiar en él."""
    datos = _json(contenido)
    if isinstance(datos, dict):
        datos = datos.get("propuestas")
    if not isinstance(datos, list):
        return None

    propuestas = []
    for item in datos[:MAXIMO_DE_PROPUESTAS]:
        propuesta = _propuesta(item, hoy)
        # Un nombre que no está en la frase es un invento del modelo, como el
        # «Ojo de bife» que copiaba de un ejemplo viejo del prompt.
        if propuesta is not None and _respaldado(propuesta.nombre, texto):
            propuestas.append(propuesta)
    return propuestas or None


def _json(contenido: str) -> Any:
    """Lee el JSON aunque el modelo lo envuelva en un bloque de código."""
    limpio = contenido.strip()
    if limpio.startswith("```"):
        lineas = limpio.splitlines()[1:]
        if lineas and lineas[-1].strip().startswith("```"):
            lineas = lineas[:-1]
        limpio = "\n".join(lineas).strip()

    try:
        return json.loads(limpio)
    except json.JSONDecodeError:
        inicio = limpio.find("{")
        fin = limpio.rfind("}")
        if inicio < 0 or fin <= inicio:
            raise
        return json.loads(limpio[inicio : fin + 1])


def _propuesta(datos: Any, hoy: date) -> Propuesta | None:
    """Una propuesta del modelo, o `None` si no sirve para el dominio."""
    if not isinstance(datos, dict):
        return None
    try:
        accion = Accion(str(datos.get("accion") or ""))
    except ValueError:
        return None

    nombre = _texto(datos.get("nombre"))
    if not nombre:
        return None

    if accion is Accion.AGREGAR_COMIDA:
        return _comida(datos, nombre, hoy)
    if accion is Accion.AGREGAR_TAREA:
        return _tarea(datos, nombre, hoy)
    if accion is Accion.MOVER_COMIDA:
        return _movimiento(datos, nombre)
    return Propuesta(accion=Accion.MARCAR_HECHA, nombre=nombre)


def _comida(datos: dict[str, Any], nombre: str, hoy: date) -> Propuesta | None:
    # Los avisos se calculan acá y no se copian del modelo: así son verdaderos.
    # El modelo solía decir «asumí la heladera» aunque la frase ya la nombrara.
    medio = _medio(datos.get("medio"))
    avisos = []
    if medio is None:
        medio = MedioConservacion.REFRIGERADA
        avisos.append(AVISO_HELADERA)

    cantidad = _entero(datos.get("cantidad"))
    if _es_fraccion(datos.get("cantidad")):
        cantidad = 1
        avisos.append(AVISO_FRACCION)

    return Propuesta(
        accion=Accion.AGREGAR_COMIDA,
        nombre=nombre,
        cantidad=cantidad,
        medio=medio,
        tipo=_tipo(datos.get("tipo")),
        fecha_limite=_fecha(datos.get("fecha_limite"), hoy),
        avisos=tuple(avisos),
    )


def _tarea(datos: dict[str, Any], nombre: str, hoy: date) -> Propuesta:
    return Propuesta(
        accion=Accion.AGREGAR_TAREA,
        nombre=nombre,
        fecha_limite=_fecha(datos.get("fecha_limite"), hoy),
        responsable=_texto(datos.get("responsable")),
    )


def _movimiento(datos: dict[str, Any], nombre: str) -> Propuesta | None:
    desde = _medio(datos.get("desde"))
    hacia = _medio(datos.get("hacia"))
    if desde is None and hacia is not None:
        desde = MEDIO_OPUESTO[hacia]
    if desde is None or hacia is None:
        return None
    return Propuesta(
        accion=Accion.MOVER_COMIDA, nombre=nombre, desde=desde, hacia=hacia
    )


def _texto(valor: Any) -> str | None:
    if not isinstance(valor, str):
        return None
    limpio = valor.strip()
    return limpio or None


def _medio(valor: Any) -> MedioConservacion | None:
    if not isinstance(valor, str):
        return None
    return MEDIOS.get(valor.strip().lower())


def _tipo(valor: Any) -> TipoComida:
    if isinstance(valor, str):
        try:
            return TipoComida(valor.strip().lower())
        except ValueError:
            pass
    return TipoComida.OTRO


def _entero(valor: Any) -> int:
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return 1
    return numero if numero > 0 else 1


def _es_fraccion(valor: Any) -> bool:
    """Reconoce «medio», «1/2» o «un cuarto», que no se pueden guardar."""
    if not isinstance(valor, str):
        return False
    return any(palabra in valor.lower() for palabra in FRACCIONES_DE_TEXTO)


def _fecha(valor: Any, hoy: date) -> date | None:
    if not isinstance(valor, str) or not valor.strip():
        return None
    try:
        return date.fromisoformat(valor.strip()[:10])
    except ValueError:
        return None


PALABRAS_VACIAS = {
    "para",
    "con",
    "del",
    "los",
    "las",
    "una",
    "uno",
    "que",
    "por",
    "mas",
}


def _respaldado(nombre: str, texto: str) -> bool:
    """Dice si el nombre nace de la frase y no es un invento del modelo."""
    palabras = _significativas(nombre)
    if not palabras:
        return True
    dichas = _significativas(texto)
    return any(_parecida(palabra, dicha) for palabra in palabras for dicha in dichas)


def _significativas(texto: str) -> list[str]:
    """Palabras con acentos quitados, sin las cortas ni las vacías."""
    sin_acentos = unicodedata.normalize("NFD", texto.lower())
    sin_acentos = "".join(c for c in sin_acentos if unicodedata.category(c) != "Mn")
    return [
        palabra
        for palabra in re.findall(r"[a-z0-9]+", sin_acentos)
        if len(palabra) >= 4 and palabra not in PALABRAS_VACIAS
    ]


def _parecida(palabra: str, dicha: str) -> bool:
    """Acepta plurales y palabras contenidas: «huevo» con «huevos»."""
    if palabra in dicha or dicha in palabra:
        return True
    return len(palabra) >= 4 and len(dicha) >= 4 and palabra[:4] == dicha[:4]
