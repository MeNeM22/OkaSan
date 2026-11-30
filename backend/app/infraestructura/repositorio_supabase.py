"""Repositorio que guarda el estado en Supabase (Postgres).

Guarda el mismo documento que `RepositorioJson`, pero una fila por hogar. La
aplicación corre en otro lado; Supabase solo conserva los datos. La clave es el
hash del token: el token en claro nunca se guarda.
"""

from __future__ import annotations

import json
from typing import Any

import psycopg

from app.domain.errores import ObjetoInvalidoError
from app.estado import Estado
from app.hogares import es_id_valido
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.mapper import datos_a_estado, estado_a_datos


class RepositorioSupabase:
    """Implementación del puerto `RepositorioEstado` usando Postgres."""

    def __init__(self, dsn: str) -> None:
        if not isinstance(dsn, str) or not dsn:
            raise ErrorDeDatosGuardados("Falta la cadena de conexión a Supabase")
        self._dsn = dsn

    def cargar(self, hogar_id: str) -> Estado | None:
        """Devuelve el estado de ese hogar, o None si no tiene fila."""
        if not es_id_valido(hogar_id):
            raise ObjetoInvalidoError("El id de hogar no es válido")
        try:
            with psycopg.connect(self._dsn, prepare_threshold=None) as conn:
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
        if not isinstance(estado, Estado):
            raise ObjetoInvalidoError("Solo se puede guardar un Estado")
        if not es_id_valido(hogar_id):
            raise ObjetoInvalidoError("El id de hogar no es válido")
        contenido = json.dumps(estado_a_datos(estado), ensure_ascii=False)
        try:
            with psycopg.connect(self._dsn, prepare_threshold=None) as conn:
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
