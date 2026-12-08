"""Fechas dichas en voz: hoy, mañana, el viernes, el 10 de diciembre.

Trabaja sobre texto ya normalizado (sin tildes ni signos), que es lo que deja
`app.voz.vocabulario.limpiar`. Devuelve además el texto sin la expresión de
fecha, para que el nombre de la tarea o de la comida quede limpio.
"""

from __future__ import annotations

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

from app.calendario import DIAS_POR_NOMBRE, MESES_POR_NOMBRE
from app.voz.vocabulario import numero_de

ESPACIOS = re.compile(r"\s+")

DIAS_RE = "|".join(DIAS_POR_NOMBRE)
MESES_RE = "|".join(MESES_POR_NOMBRE)

PASADO_MANANA = re.compile(r"\bpasado manana\b")
RELATIVO = re.compile(r"\b(hoy|manana|ayer)\b")
EN_DIAS = re.compile(r"\ben (\d{1,2}|[a-z]+) dias?\b")
DIA_SEMANA = re.compile(rf"\b(?:el |este |para el )?({DIAS_RE})(?: que viene)?\b")
DIA_Y_MES = re.compile(rf"\b(?:el )?(\d{{1,2}}) de ({MESES_RE})(?: de (\d{{4}}))?\b")
FECHA_NUMERICA = re.compile(r"\bel (\d{1,2}) del? (\d{1,2})(?: del? (\d{4}))?\b")
DIA_SUELTO = re.compile(r"\bel (\d{1,2})\b(?! de)")

RELATIVOS = {"hoy": 0, "manana": 1, "ayer": -1}


@dataclass(frozen=True, slots=True)
class FechaDicha:
    """La fecha encontrada y el tramo del texto que la nombraba."""

    fecha: date
    inicio: int
    fin: int


def separar_fecha(texto: str, hoy: date) -> tuple[date | None, str]:
    """Devuelve la fecha mencionada y el texto sin esa mención."""
    encontrada = buscar_fecha(texto, hoy)
    if encontrada is None:
        return None, texto
    resto = texto[: encontrada.inicio] + " " + texto[encontrada.fin :]
    return encontrada.fecha, ESPACIOS.sub(" ", resto).strip()


def interpretar_fecha(texto: str, hoy: date) -> date | None:
    """La fecha que menciona el texto, si menciona alguna."""
    return separar_fecha(texto, hoy)[0]


def buscar_fecha(texto: str, hoy: date) -> FechaDicha | None:
    """Busca una fecha en el texto y devuelve también dónde estaba."""
    if (encontrado := PASADO_MANANA.search(texto)) is not None:
        return _dicha(encontrado, hoy + timedelta(days=2))

    if (encontrado := RELATIVO.search(texto)) is not None:
        return _dicha(encontrado, hoy + timedelta(days=RELATIVOS[encontrado.group(1)]))

    if (encontrado := EN_DIAS.search(texto)) is not None:
        cantidad = numero_de(encontrado.group(1))
        if cantidad is not None:
            return _dicha(encontrado, hoy + timedelta(days=cantidad))

    if (encontrado := DIA_SEMANA.search(texto)) is not None:
        proximo = _proximo_dia_semana(DIAS_POR_NOMBRE[encontrado.group(1)], hoy)
        return _dicha(encontrado, proximo)

    if (encontrado := DIA_Y_MES.search(texto)) is not None:
        return _desde_partes(encontrado, hoy)

    if (encontrado := FECHA_NUMERICA.search(texto)) is not None:
        return _desde_partes(encontrado, hoy)

    if (encontrado := DIA_SUELTO.search(texto)) is not None:
        return _desde_partes(encontrado, hoy)

    return None


def _dicha(encontrado: re.Match[str], fecha: date) -> FechaDicha:
    return FechaDicha(fecha=fecha, inicio=encontrado.start(), fin=encontrado.end())


def _proximo_dia_semana(dia: int, hoy: date) -> date:
    """El próximo día con ese nombre; si hoy es ese día, el de la semana que viene."""
    adelanto = (dia - hoy.weekday()) % 7 or 7
    return hoy + timedelta(days=adelanto)


def _desde_partes(encontrado: re.Match[str], hoy: date) -> FechaDicha | None:
    partes = encontrado.groups()
    try:
        return _dicha(encontrado, _armar_fecha(partes, hoy))
    except ValueError:
        # Una fecha imposible ("31 de febrero") se ignora: no se inventa nada.
        return None


def _armar_fecha(partes: tuple[str | None, ...], hoy: date) -> date:
    """Interpreta las partes capturadas por las expresiones de fecha."""
    if len(partes) == 1:
        dia, mes, anio = partes[0], None, None
    elif len(partes) == 3:
        dia, mes, anio = partes
    else:
        dia, mes = partes
        anio = None

    if mes is None:
        return _proximo_dia_del_mes(int(dia), None, hoy)

    numero_mes = int(mes) if mes.isdigit() else MESES_POR_NOMBRE[mes]
    if anio is not None:
        return date(int(anio), numero_mes, int(dia))

    candidata = _fecha_valida(hoy.year, numero_mes, int(dia))
    if candidata < hoy:
        candidata = _fecha_valida(hoy.year + 1, numero_mes, int(dia))
    return candidata


def _proximo_dia_del_mes(dia: int, mes: int | None, hoy: date) -> date:
    """El próximo día de ese número, en este mes o en el siguiente."""
    if mes is not None:
        return _fecha_valida(hoy.year, mes, dia)

    if dia >= hoy.day:
        return _fecha_valida(hoy.year, hoy.month, dia)

    anio, mes_siguiente = (hoy.year + 1, 1) if hoy.month == 12 else (hoy.year, hoy.month + 1)
    return _fecha_valida(anio, mes_siguiente, dia)


def _fecha_valida(anio: int, mes: int, dia: int) -> date:
    """Crea la fecha y falla con ValueError si el día no existe en ese mes."""
    ultimo_dia = monthrange(anio, mes)[1]
    if not 1 <= dia <= ultimo_dia:
        raise ValueError(f"{dia}/{mes}/{anio} no existe")
    return date(anio, mes, dia)
