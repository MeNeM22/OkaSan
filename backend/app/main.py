"""Punto de entrada del servidor HTTP.

Para levantarlo: `uv run uvicorn app.main:app --reload`.
Por defecto usa la carpeta datos/ (un JSON por hogar). Para usar Supabase:

    OKASAN_PERSISTENCIA=supabase DATABASE_URL=... uv run uvicorn app.main:app
"""

from __future__ import annotations

from app.programa import crear_app_con_hogares, crear_repositorio

app = crear_app_con_hogares(crear_repositorio())

__all__ = ["app", "crear_repositorio"]
