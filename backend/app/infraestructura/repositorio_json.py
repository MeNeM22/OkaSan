"""Repositorio que guarda el estado de cada hogar en un archivo JSON.

La escritura es atómica: primero se escribe un archivo temporal y recién
después se reemplaza el original. Así una interrupción no deja el JSON a medias.
Cada hogar tiene su propio archivo, nombrado con el hash de su token.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.estado import Estado
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.guardado import documento_de, validar_estado, validar_hogar
from app.infraestructura.mapper import datos_a_estado

VARIABLE_RUTA_DATOS = "OKASAN_DATOS"
RUTA_DATOS_POR_DEFECTO = "datos"
SUFIJO_TEMPORAL = ".tmp"


class RepositorioJson:
    """Implementación del puerto `RepositorioEstado` usando un archivo por hogar."""

    def __init__(self, directorio: str | Path) -> None:
        self._directorio = Path(directorio)

    def _ruta(self, hogar_id: str) -> Path:
        validar_hogar(hogar_id)
        return self._directorio / f"{hogar_id}.json"

    def cargar(self, hogar_id: str) -> Estado | None:
        """Devuelve el estado del hogar o None si no tiene archivo todavía."""
        ruta = self._ruta(hogar_id)
        if not ruta.exists():
            return None
        try:
            datos: Any = json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ErrorDeDatosGuardados(f"No se pudo leer '{ruta}': {exc}") from exc
        return datos_a_estado(datos)

    def guardar(self, estado: Estado, hogar_id: str) -> None:
        """Guarda el estado del hogar, reemplazando el archivo anterior."""
        validar_estado(estado)
        ruta = self._ruta(hogar_id)
        contenido = documento_de(estado, legible=True)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_name(ruta.name + SUFIJO_TEMPORAL)
        try:
            temporal.write_text(contenido, encoding="utf-8")
            temporal.replace(ruta)
        except OSError as exc:
            raise ErrorDeDatosGuardados(f"No se pudo guardar '{ruta}': {exc}") from exc
        finally:
            temporal.unlink(missing_ok=True)
