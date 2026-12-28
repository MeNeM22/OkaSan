# OkaSan

[![Tests](https://github.com/MeNeM22/OkaSan/actions/workflows/tests.yml/badge.svg)](https://github.com/MeNeM22/OkaSan/actions/workflows/tests.yml)

OkaSan es una app para organizar la heladera y las tareas de una casa compartida. Reemplaza la hoja de cálculo y los mensajes sueltos: muestra qué comida hay, qué vence primero y qué falta hacer, desde el celular o la computadora.

**Demo:** [https://okasan.onrender.com](https://okasan.onrender.com)

## Métodos aplicados y decisiones de diseño

**POO: reglas encapsuladas en objetos válidos.** El dominio modela comidas, contenedores, tareas, personas y equipos como objetos que validan su estado al construirse y antes de cada mutación. Las comidas se organizan con herencia (`Carne`, `Pescado`, `Fruta`, `Verdura`, `Pasta`, `Lacteo`) y cada subclase define su tipo y sus plazos de conservación. Los errores son propios del dominio (`ComidaEnUsoError`, `EstadoInvalidoError`, entre otros) y la validación no depende de la API ni de la web. Esta decisión evita que una operación rechazada deje datos a medias, concentra las reglas en un solo lugar y permite sumar tipos de comida sin repartir condicionales por las capas externas.

**Arquitectura hexagonal y adaptadores.** El dominio no importa FastAPI, SQL ni variables de entorno. `SistemaHogar` coordina las operaciones y depende de un puerto de salida, `RepositorioEstado`, que define la carga y el guardado con control de versión. Dos adaptadores implementan ese contrato: archivos JSON para desarrollo local y Supabase/PostgreSQL para producción. `programa.py` es el punto de composición que elige el adaptador según el entorno. Los controladores web y de la API son adaptadores de entrada que comparten la misma lógica de aplicación, y un mapper traduce entre objetos del dominio y datos planos, reconstruyendo al cargar las referencias que no se persisten. El valor está en que las reglas se prueban sin base de datos ni servicios externos, y cambiar la persistencia no obliga a reescribir el dominio.

**Guardado concurrente: concurrencia optimista.** Un hogar puede estar abierto en varios dispositivos al mismo tiempo. Por eso cada estado se guarda con una versión: el adaptador escribe solo si la versión esperada sigue siendo la actual; si otra persona guardó antes, `SistemaHogar` recarga el estado, vuelve a aplicar el cambio y reintenta hasta tres veces. Si el conflicto persiste, la API responde `409` y la web pide recargar sin sobrescribir. En JSON la revisión se protege con un candado; en Supabase, el `UPDATE` condicional y el `INSERT ... ON CONFLICT DO NOTHING` resuelven la comparación y la escritura en una sola sentencia. Esto evita pérdidas silenciosas de cambios, un problema real cuando dos personas usan el mismo link.

**TDD y pruebas automatizadas.** Cada regla nueva se implementó a partir de un test que fallaba y después se hizo pasar. La suite cubre dominio, persistencia con JSON real y Supabase simulado, conflictos de versión, sesión por hogar, API, web y voz. Son más de 450 tests, con 96 % de cobertura y `ruff` sin avisos. GitHub Actions ejecuta las mismas comprobaciones en cada push y pull request, y falla si la cobertura baja del 95 %, así que la calidad se verifica de forma continua. El valor es doble: permite refactorizar con seguridad y deja el comportamiento documentado en casos ejecutables.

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

## Tres decisiones técnicas

- **Dominio sin frameworks ni base de datos.** Las reglas viven en `backend/app/domain/` y no dependen de FastAPI, SQL ni variables de entorno. Motivo: se pueden probar y cambiar sin infraestructura. Costo: hacen falta adaptadores y un mapper entre el dominio y los datos guardados.
- **El link es la credencial.** Cada hogar es un token de 22 caracteres que se pasa por link; no hay registro ni contraseñas. Se guarda solo su hash, pero cualquiera con el link puede editar o borrar los datos de ese hogar. Motivo: compartir una casa no debería exigir crear cuentas. Costo: no hay roles ni recuperación del link.
- **La IA propone, no guarda.** El dictado devuelve propuestas y la persona confirma cada una; un error del modelo no toca la heladera. Motivo: el lenguaje natural es ambiguo y la confirmación evita guardar una interpretación equivocada. Costo: un paso más de confirmación y dependencia de un servicio externo (Groq) y su cupo; si falla, se usan las reglas.

## Qué se puede hacer

- **Crear un hogar sin cuenta** y compartirlo con un link; admite varias heladeras y freezers con nombre propio.
- **Guardar comidas** en frío o freezer, con fecha manual o estimada por tipo, búsqueda, filtros y aviso de lo vencido en el inicio.
- **Organizar tareas** en un tablero de tres columnas (pendiente, en curso y hecha), con responsable, fecha límite y arrastre.
- **Dictar acciones** por voz: la app propone qué hacer y pide confirmación antes de guardar. Sin clave de IA usa un intérprete de reglas.
- **Usarla desde el celular o la computadora**, con modo claro y oscuro, sin instalar nada.

## Capturas

<p align="center">
  <img src="docs/capturas/inicio-escritorio.png" alt="Inicio con el aviso de vencidos y las tarjetas de resumen" width="48%" />
  <img src="docs/capturas/comidas-escritorio.png" alt="Comidas agrupadas por equipo, con filtros y búsqueda" width="48%" />
</p>
<p align="center">
  <img src="docs/capturas/tareas-escritorio.png" alt="Tablero de tareas en tres columnas" width="48%" />
  <img src="docs/capturas/equipos-escritorio.png" alt="Heladeras y freezers del hogar" width="48%" />
</p>

Capturas de escritorio de las cuatro secciones, con un hogar de ejemplo. El detalle de las capas, el dominio y la web está en [docs/arquitectura.md](docs/arquitectura.md); las rutas y respuestas, en [docs/api.md](docs/api.md); y cómo levantarlo o desplegarlo, en [docs/despliegue.md](docs/despliegue.md).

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

OkaSan is a household management app built with Python, FastAPI, Jinja and SQL. The codebase applies object-oriented domain modeling, a hexagonal architecture with interchangeable JSON and Supabase adapters, optimistic concurrency control, and a test-driven workflow backed by automated tests, coverage gating and continuous integration. Households are shared through an opaque link. The voice feature proposes actions and never persists them without confirmation. The repository includes migrations, a Render blueprint and a GitHub Actions workflow.
