# Cómo correrlo, probarlo y desplegarlo

## Requisitos y ejecución local

Hace falta Python 3.12 o más nuevo y [uv](https://docs.astral.sh/uv/). Desde `backend/`:

```bash
uv sync
uv run pytest -q
uv run ruff check .
uv run uvicorn app.main:app --reload
```

La web queda en `http://127.0.0.1:8000/` (o `/web`) y la documentación interactiva de la API en `http://127.0.0.1:8000/docs`. Al entrar por primera vez aparece la bienvenida para crear un hogar o unirse con un código; al crear uno, la web muestra el link para compartirlo. Por defecto se usa un archivo JSON por hogar en `backend/datos/` (o en la carpeta que indique `OKASAN_DATOS`). `backend/datos/` está ignorado por git.

## Tests e integración continua

Los tests no llaman a servicios externos. Comandos locales desde `backend/`:

```bash
uv run pytest -q
uv run ruff check .
uv run pytest -q --cov=app --cov-report=term-missing --cov-fail-under=95
```

La integración continua está en `.github/workflows/tests.yml` y corre en cada push y pull request: usa `uv sync --frozen`, después `uv run ruff check .` y `uv run pytest -q --cov=app --cov-report=term-missing --cov-fail-under=95`. El trabajo tiene permisos de solo lectura y no usa claves. El mismo comando debe pasar en local; la cobertura tiene que quedar en 95 % o más.

Para comprobar en GitHub que corrió bien: entrá a la pestaña **Actions** del repositorio y abrí el último trabajo **Tests**; tiene que estar en verde. La insignia del README muestra ese mismo estado. Si el workflow cambia o el repositorio es un fork, el enlace de la insignia apunta a `MeNeM22/OkaSan` y hay que ajustarlo.

## Variables de entorno

`backend/.env.example` es la plantilla; `backend/.env` está ignorado por git y nunca se sube. `app/programa.py` carga `backend/.env` al arrancar.

| Variable | Para qué sirve |
| --- | --- |
| `OKASAN_PERSISTENCIA` | `json` (por defecto) o `supabase` |
| `OKASAN_DATOS` | Carpeta de archivos JSON por hogar; por defecto `datos` (relativa a donde corre uvicorn) |
| `DATABASE_URL` | Cadena de conexión a Supabase/Postgres; obligatoria si `OKASAN_PERSISTENCIA=supabase` |
| `VOZ_IA_CLAVE` | Clave opcional del modelo de lenguaje para el dictado. Sin clave se usan las reglas |
| `VOZ_IA_URL` | URL compatible con OpenAI; por defecto `https://api.groq.com/openai/v1/chat/completions` |
| `VOZ_IA_MODELO` | Modelo a usar; por defecto `openai/gpt-oss-20b` |

La clave de IA vive solo en el servidor. El dictado manda la frase al proveedor para interpretarla; no manda nada del hogar. Si no hay clave, no hay internet o el cupo gratuito se agota, el dictado sigue con el intérprete de reglas.

## Persistencia local

Cada hogar se guarda en un archivo `datos/<hash>.json`, con el hash SHA-256 del token. Cada archivo lleva `"version": 2` (formato) y `"revision"` (guardados); los archivos viejos sin `revision` valen 0 y los de versión 1 se migran al cargar a un solo aparato «Heladera». Si se cambia `OKASAN_DATOS`, los hogares nuevos se crean en la carpeta nueva; los viejos no se mueven solos.

Los archivos se escriben con un temporal y un reemplazo atómico. Dos guardados simultáneos sobre el mismo hogar se comparan bajo un candado por revisión y, si chocan, el sistema recarga y reintenta hasta tres veces.

## Supabase

Supabase conserva los datos y Render corre la app; el navegador sigue hablando solo con FastAPI. El desarrollo local no cambia: si no se define `OKASAN_PERSISTENCIA`, se usan archivos JSON.

1. Crear un proyecto en Supabase y ejecutar en el SQL Editor `backend/migraciones/001_estado.sql`, `backend/migraciones/002_hogares.sql` (columna `hogar`, única por fila) y `backend/migraciones/003_hogares_id.sql` (id automático: la tabla original solo admitía `id = 1`).
2. Copiar la cadena de conexión **Transaction pooler** (PostgreSQL, puerto `6543`).
3. En Render, crear un *Web Service* conectado a `MeNeM22/OkaSan`. El repo incluye `render.yaml` con el build y el arranque; solo hay que cargar `DATABASE_URL` en *Environment*. El blueprint ya define `OKASAN_PERSISTENCIA=supabase` y el chequeo de salud en `/health`.
4. Si hace falta pasar un archivo viejo a un hogar, hacerlo una sola vez desde `backend/` con la misma `DATABASE_URL` y un token elegido para ese hogar:

```bash
uv run python -m scripts.migrar_a_supabase <token-del-hogar>
```

   El script lee el archivo JSON viejo desde `OKASAN_DATOS` o, si no está definida, desde `backend/datos.json`; ese script es para el formato de un solo archivo, no para la carpeta `datos/`. Si el hogar ya tiene estado en Supabase, no lo sobrescribe. El link de ese hogar será `https://TU-URL/web?hogar=<token>`. Sin ese paso, la app arranca con hogares vacíos.

5. Abrir la URL de Render: aparece la bienvenida. Elegí **Crear hogar** y la web muestra el link para compartirlo con la familia. Cada hogar tiene su propio link y su propio estado.

El repositorio Supabase compara y escribe en una sola sentencia: para un hogar nuevo hace `INSERT ... ON CONFLICT (hogar) DO NOTHING` y para uno existente `UPDATE ... WHERE hogar = ... AND version = ...`. La columna `version` ya existe en la tabla (arranca en 1 y sube en cada guardado). La conexión usa el pooler de transacciones con `prepare_threshold=None`, porque no admite prepared statements.

## Render

`render.yaml` define un servicio web llamado `okasan`, con:

- Build: `pip install uv && cd backend && uv sync --frozen --active`.
- Arranque: `cd backend && uv run --frozen --active uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- Chequeo de salud: `/health`.
- Variables: `OKASAN_PERSISTENCIA=supabase` y `DATABASE_URL` sin valor fijo (se carga en el panel).

Si se configura a mano en vez de usar el blueprint, hay que repetir esos mismos comandos y variables. El dictado por voz se activa cargando `VOZ_IA_CLAVE` en *Environment* de Render (opcional).

## Seguridad y límites

Cualquiera con el link de un hogar puede cargar o borrar **los datos de ese hogar**; los demás no se ven afectados. No hay login: el link es la credencial, así que conviene tratarlo como tal y no publicar el de un hogar real en capturas ni en el repositorio. En la base se guarda solo el hash del token.

Hoy no hay límites de uso ni de largo para todos los campos, no hay roles ni recuperación de links, y un fallo de guardado devuelve el detalle técnico en la respuesta `500`. Los pasos pendientes están listados en [arquitectura.md](arquitectura.md#próximos-pasos).
