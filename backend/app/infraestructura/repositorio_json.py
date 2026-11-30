"""Repositorio que guarda el estado de cada hogar en un archivo JSON.

La escritura es atómica: primero se escribe un archivo temporal y recién
después se reemplaza el original. Así una interrupción no deja el JSON a medias.
Cada hogar tiene su propio archivo, nombrado con el hash de su token.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.domain.errores import ObjetoInvalidoError
from app.estado import Estado
from app.hogares import es_id_valido
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.mapper import datos_a_estado, estado_a_datos

SUFIJO_TEMPORAL = ".tmp"


class RepositorioJson:
    """Implementación del puerto `RepositorioEstado` usando un archivo por hogar."""

    def __init__(self, directorio: str | Path) -> None:
        self._directorio = Path(directorio)

    def _ruta(self, hogar_id: str) -> Path:
        if not es_id_valido(hogar_id):
            raise ObjetoInvalidoError("El id de hogar no es válido")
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
        if not isinstance(estado, Estado):
            raise ObjetoInvalidoError("Solo se puede guardar un Estado")
        ruta = self._ruta(hogar_id)
        contenido = json.dumps(estado_a_datos(estado), ensure_ascii=False, indent=2) + "\n"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = ruta.with_name(ruta.name + SUFIJO_TEMPORAL)
        try:
            temporal.write_text(contenido, encoding="utf-8")
            temporal.replace(ruta)
        except OSError as exc:
            raise ErrorDeDatosGuardados(f"No se pudo guardar '{ruta}': {exc}") from exc
        finally:
            temporal.unlink(missing_ok=True)
