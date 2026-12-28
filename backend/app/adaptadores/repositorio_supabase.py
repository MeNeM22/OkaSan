"""Repositorio que guarda el estado en Supabase (Postgres).

Guarda el mismo documento que `RepositorioJson`, pero una fila por hogar. La
aplicación corre en otro lado; Supabase solo conserva los datos. La clave es el
hash del token: el token en claro nunca se guarda.

La columna `version` controla los guardados simultáneos: comparar y escribir es
una sola sentencia. Un hogar nuevo se inserta sin pisar uno existente.
"""

from __future__ import annotations

import json
from typing import Any

import psycopg

from app.adaptadores.errores import ConflictoDeVersionError, ErrorDeDatosGuardados
from app.adaptadores.guardado import documento_de, validar_estado, validar_hogar
from app.adaptadores.mapper import datos_a_estado
from app.domain.estado import Estado


class RepositorioSupabase:
    """Implementación del puerto `RepositorioEstado` usando Postgres."""

    def __init__(self, dsn: str) -> None:
        if not isinstance(dsn, str) or not dsn:
            raise ErrorDeDatosGuardados("Falta la cadena de conexión a Supabase")
        self._dsn = dsn

    def _conectar(self) -> psycopg.Connection:
        """Una conexión nueva por operación: el estado no queda abierto."""
        return psycopg.connect(self._dsn, prepare_threshold=None)

    def cargar(self, hogar_id: str) -> tuple[Estado, int] | None:
        """Devuelve el estado de ese hogar y su versión, o None si no tiene fila."""
        validar_hogar(hogar_id)
        try:
            with self._conectar() as conn:
                fila = conn.execute(
                    "SELECT datos, version FROM estado WHERE hogar = %s", (hogar_id,)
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
        return datos_a_estado(datos), int(fila[1])

    def guardar(self, estado: Estado, hogar_id: str, version_esperada: int) -> int:
        """Guarda el estado si la versión coincide y devuelve la nueva.

        Para un hogar nuevo (versión esperada 0) inserta sin pisar una fila que
        ya exista. Para uno existente actualiza solo si la versión es la leída.
        """
        validar_estado(estado)
        validar_hogar(hogar_id)
        contenido = documento_de(estado)
        try:
            with self._conectar() as conn:
                if version_esperada == 0:
                    fila = conn.execute(
                        """INSERT INTO estado (hogar, datos) VALUES (%s, %s)
                           ON CONFLICT (hogar) DO NOTHING
                           RETURNING version""",
                        (hogar_id, contenido),
                    ).fetchone()
                else:
                    fila = conn.execute(
                        """UPDATE estado
                           SET datos = %s,
                               version = version + 1,
                               actualizado_en = now()
                           WHERE hogar = %s AND version = %s
                           RETURNING version""",
                        (contenido, hogar_id, version_esperada),
                    ).fetchone()
        except psycopg.Error as exc:
            raise ErrorDeDatosGuardados(
                f"No se pudo guardar el estado en Supabase: {exc}"
            ) from exc
        if fila is None:
            raise ConflictoDeVersionError()
        return int(fila[0])
