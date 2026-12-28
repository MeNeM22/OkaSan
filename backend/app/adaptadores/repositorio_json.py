"""Repositorio que guarda el estado de cada hogar en un archivo JSON.

La escritura es atómica: primero se escribe un archivo temporal y recién
después se reemplaza el original. Así una interrupción no deja el JSON a medias.
Cada hogar tiene su propio archivo, nombrado con el hash de su token.

Cada guardado compara la revisión guardada con la esperada y, si coincide,
escribe y sube la revisión. Comparar y escribir va bajo un candado para que dos
guardados simultáneos no se pisen. Un archivo viejo sin `revision` vale 0.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from app.adaptadores.errores import ConflictoDeVersionError, ErrorDeDatosGuardados
from app.adaptadores.guardado import (
    documento_de,
    revision_de,
    validar_estado,
    validar_hogar,
)
from app.adaptadores.mapper import datos_a_estado
from app.domain.estado import Estado

VARIABLE_RUTA_DATOS = "OKASAN_DATOS"
RUTA_DATOS_POR_DEFECTO = "datos"
SUFIJO_TEMPORAL = ".tmp"

# Un solo candado para todos los repositorios JSON del proceso: el archivo es
# compartido aunque haya más de una instancia apuntando a la misma carpeta.
_CANDADO = threading.Lock()


class RepositorioJson:
    """Implementación del puerto `RepositorioEstado` usando un archivo por hogar."""

    def __init__(self, directorio: str | Path) -> None:
        self._directorio = Path(directorio)

    def _ruta(self, hogar_id: str) -> Path:
        validar_hogar(hogar_id)
        return self._directorio / f"{hogar_id}.json"

    def _leer_json(self, ruta: Path) -> Any:
        try:
            return json.loads(ruta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ErrorDeDatosGuardados(f"No se pudo leer '{ruta}': {exc}") from exc

    def _revision_guardada(self, ruta: Path) -> int:
        if not ruta.exists():
            return 0
        return revision_de(self._leer_json(ruta))

    def cargar(self, hogar_id: str) -> tuple[Estado, int] | None:
        """Devuelve el estado del hogar y su revisión, o None si no hay archivo."""
        ruta = self._ruta(hogar_id)
        if not ruta.exists():
            return None
        datos = self._leer_json(ruta)
        return datos_a_estado(datos), revision_de(datos)

    def guardar(self, estado: Estado, hogar_id: str, version_esperada: int) -> int:
        """Guarda si la revisión coincide y devuelve la nueva; si no, conflicto."""
        validar_estado(estado)
        ruta = self._ruta(hogar_id)
        with _CANDADO:
            actual = self._revision_guardada(ruta)
            if actual != version_esperada:
                raise ConflictoDeVersionError()
            nueva = actual + 1
            contenido = documento_de(estado, revision=nueva, legible=True)
            ruta.parent.mkdir(parents=True, exist_ok=True)
            temporal = ruta.with_name(ruta.name + SUFIJO_TEMPORAL)
            try:
                temporal.write_text(contenido, encoding="utf-8")
                temporal.replace(ruta)
            except OSError as exc:
                raise ErrorDeDatosGuardados(f"No se pudo guardar '{ruta}': {exc}") from exc
            finally:
                temporal.unlink(missing_ok=True)
        return nueva
