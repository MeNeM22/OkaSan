# OkaSan

[![Tests](https://github.com/MeNeM22/OkaSan/actions/workflows/tests.yml/badge.svg)](https://github.com/MeNeM22/OkaSan/actions/workflows/tests.yml)

OkaSan es una app para organizar la heladera y las tareas de una casa compartida. Reemplaza la hoja de cálculo y los mensajes sueltos: muestra qué comida hay, qué vence primero y qué falta hacer, desde el celular o la computadora.

**Demo:** [PEGÁ ACÁ LA URL DE LA DEMO]

## Capturas

| Computadora | Celular |
| --- | --- |
| ![Inicio en computadora](docs/capturas/inicio-escritorio.png) | ![Inicio en celular](docs/capturas/inicio-celular.png) |
| ![Comidas en computadora](docs/capturas/comidas-escritorio.png) | ![Comidas en celular](docs/capturas/comidas-celular.png) |

Las capturas usan un hogar de ejemplo y están en [`docs/capturas/`](docs/capturas/).

## Qué se puede hacer

- **Crear un hogar sin cuenta** y compartirlo con un link; admite varias heladeras y freezers con nombre propio.
- **Guardar comidas** en frío o freezer, con fecha manual o estimada por tipo, búsqueda, filtros y aviso de lo vencido en el inicio.
- **Organizar tareas** en un tablero de tres columnas (pendiente, en curso y hecha), con responsable, fecha límite y arrastre.
- **Dictar acciones** por voz: la app propone qué hacer y pide confirmación antes de guardar. Sin clave de IA usa un intérprete de reglas.
- **Usarla desde el celular o la computadora**, con modo claro y oscuro, sin instalar nada.

## Arquitectura

```mermaid
flowchart LR
    N["Navegador"] -->|HTML, fetch, JSON| F["FastAPI"]
    subgraph F["FastAPI"]
        W["Controladores web y plantillas"]
        A["Controladores API y sesión por hogar"]
        V["Intérprete de voz (reglas o IA)"]
    end
    W --> S["SistemaHogar"]
    A --> S
    V -.->|propuestas sin guardar| W
    S --> D["Dominio: comidas, tareas, equipos, fechas"]
    S --> P["Puerto RepositorioEstado"]
    P --> J[("JSON por hogar")]
    P --> B[("Supabase / Postgres")]
```

El detalle de las capas, el dominio y la web está en [docs/arquitectura.md](docs/arquitectura.md); las rutas y respuestas, en [docs/api.md](docs/api.md); y cómo levantarlo o desplegarlo, en [docs/despliegue.md](docs/despliegue.md).

## Tres decisiones técnicas

- **Dominio sin frameworks ni base de datos.** Las reglas viven en `backend/app/domain/` y no importan FastAPI, SQL ni variables de entorno: se prueban rápido y se puede cambiar la persistencia sin tocarlas. Costo: hacen falta adaptadores y un mapper entre el dominio y los datos guardados.
- **El link es la credencial.** Cada hogar es un token de 22 caracteres que se pasa por link; no hay registro ni contraseñas. Se guarda solo su hash, pero cualquiera con el link puede editar o borrar los datos de ese hogar: no hay roles ni recuperación.
- **La IA propone, no guarda.** El dictado devuelve propuestas y la persona confirma cada una; un error del modelo no toca la heladera. Costo: un paso más de confirmación y dependencia de un servicio externo (Groq) y su cupo; si falla, se usan las reglas.

## Cómo correrlo

Desde `backend/`:

```bash
uv sync
uv run pytest -q
uv run ruff check .
uv run uvicorn app.main:app --reload
```

Abrí `http://127.0.0.1:8000/`. La API interactiva está en `/docs`. Para Supabase, variables de entorno y Render, seguí [docs/despliegue.md](docs/despliegue.md).

## Limitaciones conocidas y próximos pasos

- Comidas y tareas se identifican por nombre: todavía no se puede consumir una parte ni editar una comida, y un nombre con `/` no se puede borrar por la API.
- No hay login ni permisos: el link es la única llave. Tampoco hay límites de uso, y los nombres de comidas y tareas no tienen tope de largo.
- La calidad del dictado con IA no está medida contra las reglas, y el intérprete de reglas entiende menos frases que el modelo.
- Próximos pasos: consumir y editar comidas, lotes con fecha propia, límites de uso, errores más cuidados y dividir el JS y el CSS.

## English summary

OkaSan is a small household manager built with Python, FastAPI, Jinja and SQL. The domain has no framework or database dependencies; JSON files or Supabase store the state behind one port. A household is shared through an opaque link, and optimistic concurrency prevents lost saves when two people edit at once. The voice feature proposes actions and never saves without confirmation. The repository includes a Render blueprint, Supabase migrations and a GitHub Actions workflow.
