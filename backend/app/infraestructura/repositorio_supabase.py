"""Repositorio que guarda el estado en Supabase (Postgres).

Guarda el mismo documento que `RepositorioJson`, pero en una tabla con una sola
fila. La aplicación corre en otro lado; Supabase solo conserva los datos.
"""

from __future__ import annotations

import json
from typing import Any

import psycopg

from app.domain.errores import ObjetoInvalidoError
from app.estado import Estado
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.mapper import datos_a_estado, estado_a_datos

ID_ESTADO = 1


class RepositorioSupabase:
    """Implementación del puerto `RepositorioEstado` usando Postgres."""

    def __init__(self, dsn: str) -> None:
        if not isinstance(dsn, str) or not dsn:
            raise ErrorDeDatosGuardados("Falta la cadena de conexión a Supabase")
        self._dsn = dsn

    def cargar(self) -> Estado | None:
        """Devuelve el estado guardado en Supabase, o None si no hay ninguno."""
        try:
            with psycopg.connect(self._dsn, prepare_threshold=None) as conn:
                fila = conn.execute(
                    "SELECT datos FROM estado WHERE id = %s", (ID_ESTADO,)
                ).fetchone()
        except psycopg.Error as exc:
            raise ErrorDeDatosGuardados(
                f"No se pudo leer el estado de Supabase: {exc}"
            ) from exc
        if fila is None:
            return None
        datos: Any = fila[0]
        if isinstance(datos, str):
            datos = json.loads(datos)
        return datos_a_estado(datos)

    def guardar(self, estado: Estado) -> None:
        """Guarda el estado completo, reemplazando al anterior."""
        if not isinstance(estado, Estado):
            raise ObjetoInvalidoError("Solo se puede guardar un Estado")
        contenido = json.dumps(estado_a_datos(estado), ensure_ascii=False)
        try:
            with psycopg.connect(self._dsn, prepare_threshold=None) as conn:
                conn.execute(
                    """INSERT INTO estado (id, datos) VALUES (%s, %s)
                       ON CONFLICT (id) DO UPDATE
                       SET datos = EXCLUDED.datos,
                           version = estado.version + 1,
                           actualizado_en = now()""",
                    (ID_ESTADO, contenido),
                )
        except psycopg.Error as exc:
            raise ErrorDeDatosGuardados(
                f"No se pudo guardar el estado en Supabase: {exc}"
            ) from exc
