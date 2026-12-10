"""Repositorio que guarda el estado en Supabase (Postgres).

Guarda el mismo documento que `RepositorioJson`, pero una fila por hogar. La
aplicación corre en otro lado; Supabase solo conserva los datos. La clave es el
hash del token: el token en claro nunca se guarda.
"""

from __future__ import annotations

import json
from typing import Any

import psycopg

from app.estado import Estado
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.guardado import documento_de, validar_estado, validar_hogar
from app.infraestructura.mapper import datos_a_estado


class RepositorioSupabase:
    """Implementación del puerto `RepositorioEstado` usando Postgres."""

    def __init__(self, dsn: str) -> None:
        if not isinstance(dsn, str) or not dsn:
            raise ErrorDeDatosGuardados("Falta la cadena de conexión a Supabase")
        self._dsn = dsn

    def _conectar(self) -> psycopg.Connection:
        """Una conexión nueva por operación: el estado no queda abierto."""
        return psycopg.connect(self._dsn, prepare_threshold=None)

    def cargar(self, hogar_id: str) -> Estado | None:
        """Devuelve el estado de ese hogar, o None si no tiene fila."""
        validar_hogar(hogar_id)
        try:
            with self._conectar() as conn:
                fila = conn.execute(
                    "SELECT datos FROM estado WHERE hogar = %s", (hogar_id,)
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

    def guardar(self, estado: Estado, hogar_id: str) -> None:
        """Guarda el estado completo del hogar, reemplazando el anterior."""
        validar_estado(estado)
        validar_hogar(hogar_id)
        contenido = documento_de(estado)
        try:
            with self._conectar() as conn:
                conn.execute(
                    """INSERT INTO estado (hogar, datos) VALUES (%s, %s)
                       ON CONFLICT (hogar) DO UPDATE
                       SET datos = EXCLUDED.datos,
                           version = estado.version + 1,
                           actualizado_en = now()""",
                    (hogar_id, contenido),
                )
        except psycopg.Error as exc:
            raise ErrorDeDatosGuardados(
                f"No se pudo guardar el estado en Supabase: {exc}"
            ) from exc
