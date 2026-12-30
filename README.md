# OkaSan

[![Tests](https://github.com/MeNeM22/OkaSan/actions/workflows/tests.yml/badge.svg)](https://github.com/MeNeM22/OkaSan/actions/workflows/tests.yml)

**OkaSan** es una aplicación web para organizar los alimentos y las tareas de un hogar compartido. Permite llevar un inventario de lo que hay en cada heladera o freezer, consultar qué alimentos están próximos a vencer y coordinar las tareas de la casa desde una misma aplicación.

El proyecto nació de un problema cotidiano: la información de una casa suele estar repartida entre hojas de cálculo, mensajes y conversaciones. OkaSan busca centralizarla en un espacio compartido, accesible desde una computadora o un celular.

**[Probar la demo](https://okasan.onrender.com)**

## Funcionalidades

- **Hogares compartidos:** crear un hogar sin registrarse y compartir el acceso mediante un enlace. Cada hogar puede tener varias heladeras y freezers identificados por nombre.
- **Inventario de alimentos:** registrar comidas con nombre, tipo, cantidad y unidad de medida (unidades o gramos), asociadas a un equipo y compartimiento.
- **Vencimientos:** establecer una fecha manualmente o estimarla según el tipo de alimento y el medio de conservación. Consultar los alimentos vencidos y próximos a vencer.
- **Organización de equipos:** agregar, renombrar y administrar heladeras y freezers, cada uno con sus propios compartimientos.
- **Gestión de tareas:** organizar actividades en un tablero de tres estados (pendiente, en curso y hecha), asignar responsables y fechas límite. Las tarjetas se pueden mover mediante arrastre o controles de teclado.
- **Dictado por voz:** expresar acciones en lenguaje natural y revisar las propuestas antes de confirmarlas. Puede utilizar un modelo de IA o un intérprete de reglas local.
- **Interfaz adaptable:** utilizar la aplicación desde computadora o celular, con tema claro y oscuro.

## Capturas

<p align="center">
  <img src="docs/capturas/inicio-escritorio.png" alt="Inicio con resumen del hogar y avisos de vencimientos" width="48%" />
  <img src="docs/capturas/comidas-escritorio.png" alt="Inventario de alimentos agrupado por equipo" width="48%" />
</p>

<p align="center">
  <img src="docs/capturas/tareas-escritorio.png" alt="Tablero de tareas con tres estados" width="48%" />
  <img src="docs/capturas/equipos-escritorio.png" alt="Administración de heladeras y freezers" width="48%" />
</p>

*Capturas de las principales secciones de la aplicación, utilizando un hogar de ejemplo.*

## Stack tecnológico

| Área | Tecnologías |
|---|---|
| Lenguaje | Python 3.12+ |
| Backend | FastAPI, Pydantic |
| Persistencia | PostgreSQL, Supabase y JSON |
| Acceso a datos | psycopg 3 |
| Interfaz | Jinja2, HTML, CSS y JavaScript |
| Inteligencia artificial | API compatible con OpenAI (Groq por defecto) |
| Testing | Pytest, pytest-cov |
| Calidad de código | Ruff |
| Gestión de dependencias | uv |
| Integración continua | GitHub Actions |
| Despliegue | Render |

## Arquitectura y decisiones de diseño

El backend está organizado siguiendo una **arquitectura hexagonal (puertos y adaptadores)**. El objetivo es mantener las reglas del negocio independientes de los frameworks, la interfaz y los mecanismos de persistencia.

### Separación de responsabilidades

- **Dominio (`domain/`):** contiene las entidades, reglas de negocio, validaciones e invariantes. Modela comidas, contenedores, tareas, personas, equipos y vencimientos, sin depender de FastAPI ni de la base de datos.
- **Sistema de aplicación (`sistemas/`):** `SistemaHogar` coordina las operaciones del hogar y administra la carga, modificación y persistencia del estado.
- **Puertos (`domain/puertos/`):** `RepositorioEstado` define el contrato que debe cumplir cualquier mecanismo de almacenamiento.
- **Adaptadores (`adaptadores/`):** implementan la persistencia JSON y Supabase/PostgreSQL. También contienen el mapper que transforma los objetos del dominio en datos serializables y los reconstruye al cargar.
- **Controladores (`controladores/`):** exponen las operaciones mediante una API HTTP y una interfaz web. Ambas utilizan la misma lógica de aplicación.

`programa.py` funciona como punto de composición: selecciona el repositorio según la configuración del entorno y conecta las dependencias.

### Diagrama de arquitectura

```mermaid
flowchart TD
    N["Navegador"]

    subgraph Entrada["Adaptadores de entrada"]
        W["Controladores web + Jinja2"]
        A["Controladores API + FastAPI"]
    end

    N --> W
    N --> A

    A --> V["Intérprete de voz"]
    V --> R["Propuestas para revisión"]
    R --> N

    W --> S["SistemaHogar"]
    A --> S

    S --> D["Dominio"]
    S --> P["Puerto RepositorioEstado"]

    subgraph Salida["Adaptadores de persistencia"]
        J[("Archivos JSON")]
        B[("Supabase / PostgreSQL")]
    end

    P --> J
    P --> B
```

### Modelado del dominio y POO

El dominio utiliza programación orientada a objetos para encapsular las reglas y mantener los objetos en estados válidos.

Las comidas se modelan mediante una clase base `Comida` y especializaciones como `Carne`, `Pescado`, `Fruta`, `Verdura`, `Pasta` y `Lacteo`. Cada especialización determina su tipo y, cuando corresponde, sus datos particulares.

Las reglas de conservación están centralizadas en `domain/comidas/conservacion.py`. Esto permite estimar vencimientos según el tipo de alimento y el medio de conservación, sin distribuir esas reglas entre los controladores.

Los contenedores encapsulan las operaciones de agregado, combinación, extracción y movimiento de alimentos. Se validan las compatibilidades antes de modificar el estado para evitar operaciones parciales o inconsistentes.

También se utilizan errores propios del dominio, como `ComidaEnUsoError`, `ComidasDistintasError` y `EstadoInvalidoError`, para representar situaciones de negocio sin acoplar las reglas a respuestas HTTP.

### Persistencia intercambiable

`SistemaHogar` depende de `RepositorioEstado`, no de una implementación concreta.

Actualmente existen dos adaptadores:

- **RepositorioJson:** guarda un archivo JSON por hogar. Se utiliza como mecanismo de persistencia local.
- **RepositorioSupabase:** guarda el estado completo de cada hogar en una fila de PostgreSQL, utilizando JSONB.

El mapper se encarga de transformar el estado del dominio en datos serializables y reconstruir los objetos al recuperarlos, incluidas las referencias internas entre comidas y contenedores.

La selección del repositorio se realiza mediante variables de entorno. De esta manera, las reglas del dominio pueden ejecutarse y probarse sin levantar una base de datos.

### Control de concurrencia optimista

Un mismo hogar puede estar abierto desde varios dispositivos. Si dos personas modifican los datos al mismo tiempo, una escritura no debería sobrescribir silenciosamente la otra.

Para resolverlo, cada estado guardado tiene una versión:

1. El sistema carga el estado junto con su versión.
2. Antes de guardar, el adaptador verifica que la versión almacenada siga coincidiendo con la esperada.
3. Si coincide, guarda los cambios e incrementa la versión.
4. Si otra operación guardó antes, se produce un conflicto.
5. `SistemaHogar` recarga el estado, vuelve a aplicar la operación y reintenta hasta tres veces.

Si no puede completar la operación, la API responde con HTTP `409 Conflict` y la web informa que es necesario recargar.

En JSON, la comparación y escritura se protegen mediante un candado dentro del proceso. En PostgreSQL, la actualización compara la versión y escribe en una única sentencia SQL, evitando separar la comprobación de la escritura.

### Acceso a los hogares

OkaSan no utiliza cuentas ni contraseñas. Cada hogar se identifica mediante un token aleatorio de 22 caracteres que funciona como credencial de acceso.

El token se comparte mediante un enlace. Al ingresar, el servidor lo valida y establece una cookie `HttpOnly` para recordar el hogar en ese navegador. En la persistencia se guarda el hash SHA-256 del token, no el valor original.

Esta decisión simplifica el uso compartido dentro de una casa, pero implica que cualquier persona que tenga el enlace puede acceder y modificar los datos del hogar. Actualmente no existen roles ni permisos individuales.

### Interpretación de voz: la IA propone, el usuario confirma

El dictado por voz utiliza dos mecanismos de interpretación:

- Un modelo de lenguaje configurable, con Groq como proveedor predeterminado.
- Un intérprete de reglas propio, que funciona localmente sin depender de un servicio externo.

La interpretación devuelve propuestas de acciones, como agregar un alimento, crear una tarea, mover una comida o marcar una tarea como hecha.

La interpretación no modifica el inventario ni las tareas. Las propuestas deben revisarse y confirmarse antes de ejecutar las operaciones correspondientes.

Si no hay una clave configurada, falla el servicio externo o no se obtiene una respuesta válida, se utiliza el intérprete de reglas.

Cuando se utiliza un proveedor de IA externo, se envía la frase dictada para su interpretación, pero no el estado completo del hogar.

## Pruebas y calidad

El proyecto cuenta con más de 450 pruebas automatizadas con Pytest.

La suite contempla:

- Reglas e invariantes del dominio.
- Creación, combinación y movimiento de alimentos.
- Gestión de tareas y vencimientos.
- Persistencia con archivos JSON.
- Comportamiento del adaptador Supabase mediante pruebas simuladas.
- Conflictos de versión y modificaciones simultáneas.
- Sesiones y aislamiento entre hogares.
- Endpoints HTTP, formularios web e interpretación de voz.

También se utiliza Ruff para verificar la calidad y consistencia del código.

**Integración continua:** GitHub Actions ejecuta las comprobaciones en cada `push` y `pull_request`:

1. Instalación de dependencias mediante `uv sync --frozen`.
2. Análisis estático con `ruff check .`.
3. Ejecución de pruebas con Pytest y medición de cobertura.
4. Verificación de un umbral mínimo de cobertura del 95 %.

Las pruebas de Supabase no requieren conectarse a una base de datos real: utilizan adaptadores simulados para comprobar las consultas y el comportamiento esperado. La integración contra PostgreSQL real es una mejora pendiente.

## Cómo ejecutar el proyecto localmente

### Requisitos

- Python 3.12 o superior.
- [uv](https://docs.astral.sh/uv/).

### Instalación

Desde la raíz del repositorio:

```bash
cd backend
uv sync
```

### Ejecutar las pruebas

```bash
uv run pytest -q
```

### Verificar el código

```bash
uv run ruff check .
```

### Iniciar la aplicación

```bash
uv run uvicorn app.main:app --reload
```

Abrir:

- Aplicación web: http://127.0.0.1:8000/
- Documentación interactiva de la API: http://127.0.0.1:8000/docs

Por defecto, la aplicación utiliza archivos JSON locales para guardar los hogares.

Para utilizar Supabase, configurar las variables de entorno correspondientes en `backend/.env`. La plantilla está disponible en `backend/.env.example`.

Los detalles de configuración, migraciones, persistencia y despliegue están documentados en [docs/despliegue.md](docs/despliegue.md).

## Limitaciones conocidas y próximos pasos

OkaSan continúa en desarrollo. Entre las limitaciones actuales se encuentran:

- Los alimentos y las tareas se identifican por nombre, en lugar de utilizar identificadores independientes y estables.
- Todavía no se puede consumir una parte de una comida ni editar los datos de un alimento existente.
- Los nombres con `/` presentan una limitación al utilizar las rutas de eliminación de la API.
- El acceso se controla únicamente mediante el enlace del hogar; no hay autenticación individual, roles ni permisos.
- Todavía no hay límites generales de uso ni de longitud para todos los campos.
- El repositorio JSON utiliza un candado dentro del proceso y no está preparado para coordinar escrituras entre varios procesos independientes.
- La calidad del intérprete de IA todavía no está evaluada mediante un conjunto de referencia que permita compararlo sistemáticamente con el intérprete de reglas.

### Próximas mejoras

- Incorporar consumo parcial y edición de alimentos.
- Agregar identificadores estables para comidas y tareas.
- Implementar límites de uso y validaciones adicionales.
- Realizar pruebas de integración contra PostgreSQL real.
- Mejorar el manejo y registro de errores internos.
- Evaluar la precisión del dictado mediante casos de prueba.
- Dividir los archivos JavaScript y CSS en módulos más pequeños.

## Documentación adicional

- [Arquitectura y modelo de dominio](docs/arquitectura.md)
- [API HTTP y rutas web](docs/api.md)
- [Instalación y despliegue](docs/despliegue.md)

## English summary

OkaSan is a household management web application for shared food inventory and household tasks, built with Python and FastAPI.

The project uses object-oriented domain modeling and a hexagonal architecture with interchangeable JSON and Supabase/PostgreSQL persistence adapters. It implements optimistic concurrency control, automated testing, static code analysis and continuous integration through GitHub Actions.

Households are shared through access links, without individual accounts. The voice feature combines a local rule-based interpreter with an optional external language model. It generates proposals that must be reviewed and confirmed before any changes are persisted.
