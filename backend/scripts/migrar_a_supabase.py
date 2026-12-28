"""Pasa el estado de datos.json a un hogar de Supabase. Se ejecuta una sola vez.

Antes de correrlo hay que aplicar las tres migraciones de `backend/migraciones/`
y completar `DATABASE_URL` en el entorno o en `backend/.env`. El token que se
pasa por argumento es el que irá en el link de ese hogar; solo se guarda su
hash. Si ese hogar ya tiene estado, no lo sobrescribe.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.adaptadores.errores import ErrorDeDatosGuardados
from app.adaptadores.identidad import es_token_valido, hash_token
from app.adaptadores.mapper import datos_a_estado
from app.adaptadores.repositorio_supabase import RepositorioSupabase

RUTA_BACKEND = Path(__file__).resolve().parents[1]
load_dotenv(RUTA_BACKEND / ".env")


def main() -> int:
    if len(sys.argv) != 2 or not es_token_valido(sys.argv[1]):
        print(
            "Uso: uv run python scripts/migrar_a_supabase.py <token-del-hogar>",
            file=sys.stderr,
        )
        return 1

    hogar_id = hash_token(sys.argv[1])
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        print("Falta DATABASE_URL en el entorno o en backend/.env", file=sys.stderr)
        return 1

    ruta = Path(os.getenv("OKASAN_DATOS", RUTA_BACKEND / "datos.json"))
    if not ruta.exists():
        print(f"No existe el archivo de datos: {ruta}", file=sys.stderr)
        return 1

    repositorio = RepositorioSupabase(dsn)
    if repositorio.cargar(hogar_id) is not None:
        print("Supabase ya tiene un estado; no se sobrescribió nada.", file=sys.stderr)
        return 1

    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        repositorio.guardar(datos_a_estado(datos), hogar_id, 0)
    except (ErrorDeDatosGuardados, OSError, json.JSONDecodeError) as exc:
        print(f"No se pudo migrar el estado: {exc}", file=sys.stderr)
        return 1

    print("Estado migrado a Supabase correctamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
