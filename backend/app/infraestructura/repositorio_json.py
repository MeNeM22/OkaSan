"""Repositorio que guarda el estado en un archivo JSON.

La escritura es atómica: primero se escribe un archivo temporal y recién
después se reemplaza el original. Así una interrupción no deja el JSON a medias.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.domain.errores import ObjetoInvalidoError
from app.estado import Estado
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.mapper import datos_a_estado, estado_a_datos

SUFIJO_TEMPORAL = ".tmp"


class RepositorioJson:
    """Implementación del puerto `RepositorioEstado` usando un archivo JSON."""

    def __init__(self, ruta: str | Path) -> None:
        self._ruta = Path(ruta)

    def cargar(self) -> Estado | None:
        """Devuelve el estado guardado o None si el archivo no existe."""
        if not self._ruta.exists():
            return None
        try:
            datos: Any = json.loads(self._ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ErrorDeDatosGuardados(f"No se pudo leer '{self._ruta}': {exc}") from exc
        return datos_a_estado(datos)

    def guardar(self, estado: Estado) -> None:
        """Guarda el estado, reemplazando el archivo anterior."""
        if not isinstance(estado, Estado):
            raise ObjetoInvalidoError("Solo se puede guardar un Estado")
        contenido = json.dumps(estado_a_datos(estado), ensure_ascii=False, indent=2) + "\n"
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = self._ruta.with_name(self._ruta.name + SUFIJO_TEMPORAL)
        try:
            temporal.write_text(contenido, encoding="utf-8")
            temporal.replace(self._ruta)
        except OSError as exc:
            raise ErrorDeDatosGuardados(f"No se pudo guardar '{self._ruta}': {exc}") from exc
        finally:
            temporal.unlink(missing_ok=True)
