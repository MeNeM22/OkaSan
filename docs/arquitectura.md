# Arquitectura y modelo

OkaSan separa las reglas del hogar de la base de datos, de la API y de la web. El dominio no importa frameworks ni persistencia; el sistema de aplicación conoce un puerto de guardado y los adaptadores lo implementan. `backend/app/programa.py` es el único lugar que arma la aplicación y elige el repositorio.

## Estructura

```text
.github/workflows/tests.yml   # integración continua: ruff y pytest con cobertura
docs/                         # esta documentación y capturas
render.yaml                   # blueprint para Render
backend/
  app/
    main.py                   # punto de entrada de uvicorn
    programa.py               # composition root: repositorio, API y web
    calendario.py             # días y meses en español, compartidos por web y voz
    domain/                   # reglas del hogar, sin frameworks ni persistencia
      estado.py               # estado completo: aparatos, tareas y compartimientos
      aparato.py              # heladera, freezer o los dos, con nombre e id propios
      contenedor_comida.py    # lógica común de heladera y freezer
      heladera.py / freezer.py
      errores.py              # errores compartidos del dominio
      nombres.py              # normalización y búsqueda de nombres
      medios.py               # medio opuesto y nombre público de cada contenedor
      vencimientos.py         # días restantes y orden compartido
      fechas.py               # hoy() en hora de Argentina y parseo de fechas ISO
      hogar_id.py             # validación del id persistido (hash del token)
      puertos/
        repositorio_estado.py # contrato de guardado con versión y ConflictoDeVersionError
      comidas/                # comida y sus tipos
        comida.py             # reglas de Comida y se_pueden_combinar()
        tipo_comida.py
        conservacion.py       # plazos estimados en heladera y freezer, con fuentes
        fabrica.py            # única fábrica de comidas por tipo
        carne.py / pescado.py / fruta.py / verdura.py / pasta.py / lacteo.py
      tareas/
        persona.py
        tarea.py
        lista_tareas.py
    sistemas/
      sistema_hogar.py        # carga, guarda y reintenta cada cambio
    adaptadores/              # implementaciones de entrada/salida
      mapper.py               # dominio ↔ datos simples para guardar
      guardado.py             # validación, serialización y revisión común
      repositorio_json.py     # un archivo JSON por hogar
      repositorio_supabase.py # una fila por hogar en Postgres
      identidad.py            # token del link, hash y validación
      errores.py              # ErrorDeDatosGuardados y reexport del conflicto
    controladores/            # entrada HTTP y web
      sesion.py               # elige el hogar de cada request y maneja la cookie
      presentacion.py         # datos públicos que comparten API y web
      api/                    # salud, comidas, tareas, voz, esquemas y errores
      web/                    # inicio, bienvenida, comidas, tareas, aparatos
        formularios.py        # lectura de formularios y armado de objetos
        fechas_texto.py       # fechas legibles
        presentacion.py       # etiquetas y vistas de plantilla
        comun.py              # plantillas, estáticos y helpers de render
        estatico/             # tema.js, efectos.js y estilos.css
        plantillas/           # layout, bienvenida, inicio, comidas, tareas, etc.
    voz/                      # intérprete de reglas y modelo de lenguaje opcional
      modelos.py              # Propuesta y acciones posibles
      parser.py               # reglas en español, sin conexión
      fechas.py               # fechas relativas («mañana», «el viernes»)
      vocabulario.py          # números, alimentos, medios
      ia.py                   # proveedor compatible con OpenAI (Groq por defecto)
  tests/                      # dominio, persistencia, sistema, HTTP, web, voz y hogares
  migraciones/                # 001_estado.sql, 002_hogares.sql, 003_hogares_id.sql
  scripts/migrar_a_supabase.py
  .env.example                # plantilla de variables de entorno
```

Los errores de dominio se traducen afuera, en los controladores HTTP y web. Las pruebas no llaman a servicios externos.

## Objetos siempre válidos

Ningún objeto se puede crear en un estado inválido: la validación vive en `__post_init__` de cada clase, así que da lo mismo usar el constructor directo, `crear()` o `restaurar()`. Los mutadores validan antes de cambiar nada: una operación rechazada deja el objeto como estaba.

Cada problema tiene su error de dominio: `NombreInvalidoError`, `CantidadInvalidaError`, `FechaVencimientoInvalidaError`, `FechaEstimadaInvalidaError`, `DatoOpcionalInvalidoError`, `ObjetoInvalidoError`, `EstadoInvalidoError`, `FechaLimiteInvalidaError` y `ResponsableInvalidoError`, entre otros. `_tipo` y `_fecha_es_estimada` son derivados: no se pueden pasar al constructor para que nadie falsifique el tipo de una comida.

Los contenedores exigen comidas reales, la lista exige tareas reales y `Estado` exige al menos un aparato, ids y nombres de aparato únicos, y una lista de tareas válida. El sistema exige un repositorio que cumpla `RepositorioEstado`, un `hogar_id` válido (hash SHA-256 del token del link) y que `cargar(hogar_id)` devuelva un `Estado` con su versión o `None`. La fábrica de `app/domain/comidas/fabrica.py` es la única que decide qué clase concreta corresponde a cada `TipoComida`; la API y la web la usan por igual.

## Modelo: comida

`Comida` es mutable y tiene:

- `get_nombre()`, `get_fecha_vencimiento()`, `get_cantidad()`, `get_tipo()`, `get_unidad()`.
- `get_fecha_es_estimada()`: indica si el vencimiento lo calculó el sistema o lo puso el usuario.
- `get_dias_conservacion_recomendados()` y `get_meses_conservacion_recomendados()`.
- `get_plazo_conservacion(medio)`: días o meses según `MedioConservacion`.
- `aumentar_cantidad(cantidad)`: suma unidades **sobre la misma comida**.
- `esta_vencida(fecha_actual=None)` y `dias_para_vencer(fecha_actual=None)`: días que faltan; negativo si ya venció, `None` si no tiene fecha. El día del vencimiento cuenta como válido.
- `combinar_con(otra_comida)`: suma cantidades y conserva la fecha más próxima. Exige mismo nombre, tipo y unidad (`se_pueden_combinar()`); si no, lanza `ComidasDistintasError` sin modificar nada.
- `actualizar_vencimiento_estimado(medio)`: recalcula la fecha **solo si era estimada**; nunca cambia una fecha puesta por el usuario.

Las clases hijas fijan su `tipo` automáticamente y no hace falta pasarlo:

| Clase | Dato propio | Heladera | Freezer |
| --- | --- | --- | --- |
| `Carne` | — | 3 días | 4 meses |
| `Pescado` | `get_origen()` | 1 día | 3 meses |
| `Fruta` | `get_temporada()` | 7 días | 8 meses |
| `Verdura` | `get_temporada()` | 5 días | 8 meses |
| `Pasta` | — | — | — |
| `Lacteo` | — | — | — |

La unidad puede ser `unidades` o `gramos`. Los plazos y sus fuentes (USDA FSIS, FoodSafety.gov, FoodKeeper y NCHFP) están en `backend/app/domain/comidas/conservacion.py`. Son orientativos: no reemplazan el control visual del alimento. En freezer son plazos de **calidad**, no de seguridad: congelado a -18 °C el alimento sigue siendo seguro mientras no se descongele.

## Modelo: heladera, freezer y equipos

`ContenedorComida` es la base compartida: guarda comida, suma cantidades si el nombre ya existe, busca ignorando mayúsculas y espacios, quita y traslada. `Heladera` y `Freezer` solo definen su `medio` y con eso recalculan el vencimiento estimado al agregar.

Ambos ofrecen:

- `agregar_comida(comida)`
- `get_comidas()` (copia), `get_comidas_ordenadas_por_vencimiento()` (vencen antes primero, sin fecha al final), `get_comida_por_nombre(nombre)`, `quitar_comida(nombre)`
- `mover_comida(nombre, destino)`: quita la comida de este contenedor y la guarda en el otro, recalculando la fecha estimada. Si el destino ya tiene esa comida, valida antes de sacar nada que tengan el mismo nombre, tipo y unidad; si la unidad difiere, el error explica cuál es la diferencia y la comida queda donde estaba. Mover al mismo contenedor no cambia nada.

Una comida pertenece a un solo contenedor: agregar el mismo objeto dos veces o a otro contenedor falla con `ComidaEnUsoError`. Para cambiarla de medio se usa `mover_comida()`. Al combinar, la comida entrante no se modifica: solo cambia la que ya estaba guardada. Si se mueve a un contenedor que ya tiene esa comida, la fecha del medio anterior se recalcula antes de combinar, para que no aparezca una fecha de heladera en el freezer.

Un `Aparato` es un equipo del hogar («Heladera cocina», «Freezer garage», «Heladera chica») con uno o dos compartimientos (frío, freezer o ambos). Tiene un id corto y estable (8 caracteres hexadecimales) para que renombrarlo no rompa los formularios, y un nombre único de hasta 40 caracteres. El hogar no puede quedarse sin equipos y no se puede quitar uno que todavía tenga comidas. La web permite crear hogares de 1 a 4 equipos y sumar más después.

Ejemplo:

```python
from app.domain.comidas import Carne
from app.domain.freezer import Freezer
from app.domain.heladera import Heladera

heladera = Heladera()
freezer = Freezer()
bife = Carne.crear(nombre="Bife de chorizo", cantidad=3)

heladera.agregar_comida(bife)
heladera.mover_comida("bife de chorizo", freezer)

assert freezer.get_comidas() == [bife]
assert bife.get_cantidad() == 3
assert bife.get_fecha_es_estimada() is True
```

## Modelo: tareas

`Persona` es alguien del hogar con `get_nombre()` validado. Todavía no es un usuario con login ni tiene identificador propio.

`Tarea` es mutable y tiene:

- `get_nombre()`, `get_estado()`, `get_responsable()`, `get_fecha_limite()`.
- `cambiar_estado(estado)`: `EstadoTarea` es `PENDIENTE`, `EN_CURSO` o `HECHA` (por defecto `PENDIENTE`).
- `cambiar_nombre(nombre)` y `cambiar_fecha_limite(fecha_limite)`.
- `asignar_responsable(persona)` y `quitar_responsable()`. El responsable debe ser una `Persona`; si se pasa otro tipo se lanza `ResponsableInvalidoError`.
- `esta_vencida(fecha_actual=None)`: compara la `fecha_limite`; el día del vencimiento cuenta como válido. Una tarea `HECHA` nunca se considera vencida, aunque se haya terminado tarde. Sin fecha límite devuelve `False`.
- `dias_para_vencer(fecha_actual=None)`: días que faltan; negativo si ya pasó, `None` si no tiene fecha.

La `fecha_limite` debe ser un `date` (o `None`); si se pasa otro tipo se lanza `FechaLimiteInvalidaError`.

`ListaDeTareas` ofrece:

- `agregar_tarea(tarea)`: dos tareas con el mismo nombre no se permiten (`TareaYaExisteError`).
- `get_tareas()`, `get_tareas_ordenadas_por_vencimiento()`, `get_tarea_por_nombre(nombre)`, `tareas_pendientes()`.
- `get_tareas_por_estado(estado)`: acepta un `EstadoTarea` o su texto; un estado desconocido falla con `EstadoInvalidoError`.
- `tareas_vencidas(fecha_actual=None)`: sin hacer y con la fecha límite ya pasada.
- `tareas_proximas(fecha_actual=None)`: sin hacer y con vencimiento entre hoy y hoy + `DIAS_PARA_PROXIMAS` (7 días, constante en `lista_tareas.py`). Las vencidas quedan fuera.
- `get_tareas_por_responsable(persona)`: compara por nombre, porque `Persona` todavía no tiene identificador.
- `renombrar_tarea(nombre, nuevo_nombre)`, `marcar_como_hecha(nombre)`, `quitar_tarea(nombre)`.

Todos los filtros devuelven listas nuevas y aceptan una fecha explícita en los métodos de vencimiento, para poder probarlos sin depender del día de hoy. `tareas_pendientes()` devuelve **solo** las que están en estado `PENDIENTE` (no incluye `EN_CURSO`). La búsqueda por nombre ignora mayúsculas y espacios, igual que en los contenedores de comida.

Ejemplo:

```python
from datetime import date

from app.domain.tareas import ListaDeTareas, Persona, Tarea

ana = Persona.crear(nombre="Ana")
lista = ListaDeTareas()
lista.agregar_tarea(
    Tarea.crear(
        nombre="Sacar la basura",
        responsable=ana,
        fecha_limite=date(2026, 12, 1),
    )
)

assert lista.get_tareas_por_responsable(ana)[0].get_responsable().get_nombre() == "Ana"
assert lista.tareas_proximas(date(2026, 11, 27)) == lista.get_tareas()

lista.marcar_como_hecha("sacar la basura")
assert lista.tareas_pendientes() == []
assert lista.tareas_vencidas(date(2026, 11, 27)) == []
```

## Fechas y vencimientos

`app/domain/fechas.py` define `hoy()` con `ZoneInfo("America/Argentina/Buenos_Aires")` y la constante `ZONA_HORARIA`. «Hoy» no depende de la zona del servidor: en un servidor en UTC, desde las 21 de Argentina ya sería el día siguiente. Los tests pueden reemplazar `_ahora()` para fijar el reloj. `fecha_o_hoy()` usa la misma regla y `parsear_fecha_iso()` lee `AAAA-MM-DD` (vacío significa «sin fecha»).

`app/domain/vencimientos.py` concentra los días restantes y el orden: `dias_restantes()` calcula los días (negativo si ya pasó) y `ordenar_por_vencimiento()` devuelve una copia con fecha primero, de la más próxima a la más lejana, y sin fecha al final. Comidas y tareas exponen `dias_para_vencer()` y cada contenedor tiene su método de orden; las listas originales no se modifican.

Tanto la API (`GET /comidas`, `GET /tareas` y sus filtros) como la web usan esos métodos, así que el orden es el mismo en los dos lados. Las respuestas JSON incluyen `dias_para_vencer`. En la web, cada comida y cada tarea sin hacer muestra una etiqueta: **Vencida**, **Vence hoy**, **Vence en 1 día** o **Vence en N días**; sin fecha muestra **sin fecha**. Las tareas `HECHA` no muestran la etiqueta. La lista de comidas muestra solo la etiqueta de vencimiento, no la fecha exacta.

`SistemaHogar.get_comidas_vencidas()` devuelve las comidas vencidas de todos los equipos y los dos medios, usando `Comida.esta_vencida()`; el inicio usa esa misma regla para avisar.

## Un link por hogar

No hay usuarios ni contraseñas. Un hogar es un token opaco de 22 caracteres que viaja en el link `/web?hogar=TOKEN`. Al abrirlo, el servidor guarda el token en una cookie `HttpOnly`, `SameSite=Lax` (y `Secure` en HTTPS) y redirige a `/web` sin el query, para que el token no quede en el historial ni se filtre por `Referer`. En la base se guarda `sha256(token)`, nunca el token en claro: un volcado de la tabla no permite entrar.

- Si entrás a `/web` sin link y sin cookie, aparece la pantalla de bienvenida: podés **crear un hogar** o **unirte** pegando el link o el código de 22 caracteres que te compartieron. No se crea ni se guarda ningún hogar hasta que elegís.
- Si entrás con link, el link gana sobre la cookie que ya tuvieras.
- Al crear un hogar se guarda vacío en el acto, para que su código se pueda usar para unirse. Los hogares se crean solo desde `/web/nuevo`.
- La cookie solo recuerda el hogar en **ese navegador**: para compartirlo se usa el botón **Compartir** / **Copiar link** que aparece en la web.
- **Crear otro hogar** genera un token nuevo y deja el anterior intacto, por si querés volver.
- Un link malformado da un error amigable (`400`) con opción de crear otro hogar, nunca un `500`.
- Un link con formato válido pero de un hogar que no existe muestra la página de link no válido con código `404`.
- Si la cookie apunta a un hogar inexistente, se borra y se muestra la bienvenida; en una página privada se redirige a `/web`. Así nadie queda atrapado en un error.
- `/web`, `/web/nuevo` y `/web/unirse` funcionan aunque la cookie sea vieja. `/health`, `/docs`, `/redoc`, `/openapi.json` y los archivos estáticos siguen abiertos sin hogar.

La API usa las mismas reglas: acepta `?hogar=TOKEN` o la cookie, pero el hogar tiene que existir. Sin hogar responde `401`; con un token inexistente responde `404`; los dos casos valen también para `/voz/interpretar`. Para validar y atender un pedido se lee el estado una sola vez: `SistemaHogar` carga y la misma instancia atiende el resto del request.

## Persistencia y guardados simultáneos

Cada hogar guarda su estado completo junto: aparatos con sus compartimientos, comidas y lista de tareas. Es una sola fuente de verdad **por hogar**: un archivo en la carpeta `datos/` (`datos/<hash>.json`, o la que indique `OKASAN_DATOS`) en local, o una fila `jsonb` en Supabase cuando se define `OKASAN_PERSISTENCIA=supabase`.

- `app/adaptadores/identidad.py` genera el token del link (`secrets.token_urlsafe(16)`) y lo convierte en un hash SHA-256. Ese hash es la clave de guardado. `app/domain/hogar_id.py` valida el id guardado.
- `app/domain/puertos/repositorio_estado.py` define `RepositorioEstado` con `cargar(hogar_id)`, que devuelve `(estado, versión)` o `None`, y `guardar(estado, hogar_id, versión_esperada)`, que devuelve la versión nueva o lanza `ConflictoDeVersionError` sin escribir si otro guardó antes. El error de conflicto vive junto al puerto y `app/adaptadores/errores.py` lo reexporta.
- `app/adaptadores/repositorio_json.py` implementa ese contrato con **un archivo por hogar**, nombrado con el hash. Compara la `revision` guardada con la esperada y escribe bajo un candado; un archivo viejo sin `revision` vale `0`. Escribe un temporal y recién después reemplaza el original, para no dejar un JSON a medias si se corta la escritura.
- `app/adaptadores/repositorio_supabase.py` implementa el mismo contrato con una tabla `estado` de **una fila por hogar** (columna `hogar`, única). Compara y escribe en una sola sentencia: `UPDATE ... WHERE hogar = ... AND version = ...`; para un hogar nuevo hace `INSERT ... ON CONFLICT (hogar) DO NOTHING`. Usa el pooler de transacciones con `prepare_threshold=None`, porque no admite prepared statements.
- `app/adaptadores/mapper.py` convierte dominio ↔ datos. Guarda `nombre`, `fecha_vencimiento`, `cantidad`, `unidad`, `tipo`, `fecha_es_estimada` y, según la clase, `origen` o `temporada`. Las tareas guardan el responsable como su **nombre** porque `Persona` todavía no tiene identificador.
- El puntero que tiene cada comida hacia su contenedor **no se guarda**: se reconstruye al cargar. Por eso `Comida.restaurar()` y `ContenedorComida.restaurar_comida()` respetan la fecha guardada en vez de volver a estimarla.
- El JSON incluye `"version": 2` para el formato y `"revision"` para los guardados. El mapper también lee la versión 1: la convierte al cargar en un solo aparato «Heladera» con sus dos compartimientos y, al guardar, escribe versión 2. Una versión desconocida se rechaza con `ErrorDeDatosGuardados`, en vez de leerla mal.

Ejemplo:

```python
from app.adaptadores.identidad import hash_token
from app.adaptadores.repositorio_json import RepositorioJson
from app.domain.comidas import Carne
from app.domain.estado import Estado

hogar_id = hash_token("token-del-link")
repositorio = RepositorioJson("datos")
cargado = repositorio.cargar(hogar_id)
estado, version = cargado if cargado is not None else (Estado(), 0)
estado.heladera.agregar_comida(Carne.crear(nombre="Bife de chorizo", cantidad=3))
repositorio.guardar(estado, hogar_id, version)

otra_vez, _ = repositorio.cargar(hogar_id)
assert otra_vez.heladera.get_comida_por_nombre("bife de chorizo").get_cantidad() == 3
```

Dos personas con el mismo link ven el mismo estado. Si guardan al mismo tiempo, el servidor recarga el estado, vuelve a aplicar el cambio y reintenta hasta tres veces; si no lo logra, la API responde `409` y la web muestra «Otra persona cambió el hogar. Recargá la página y probá de nuevo.», sin pisar lo que guardó la otra persona.

## Sistema de aplicación

`SistemaHogar` es el punto de entrada para usar el hogar. Se crea con un repositorio y el `hogar_id` que atiende, **carga su estado al arrancar** (o empieza vacío si no hay nada guardado) y **guarda automáticamente después de cada cambio**. Quien lo usa no tiene que acordarse de llamar a `guardar()`; la única excepción es una mutación externa directa, que llama a `guardar()` a propósito. El alta del hogar también pasa por el sistema: `crear_hogar(aparatos)` valida los equipos iniciales y los guarda una sola vez. `existe()` indica si al cargarlo ya había un estado guardado. En la app se crea uno por request, nunca uno global compartido.

```python
from app.adaptadores.identidad import hash_token
from app.adaptadores.repositorio_json import RepositorioJson
from app.domain.comidas import Carne
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.tareas import Persona, Tarea
from app.sistemas import SistemaHogar

repositorio = RepositorioJson("datos")
servicio = SistemaHogar(repositorio, hash_token("token-del-link"))
servicio.agregar_comida(
    lambda: Carne.crear(nombre="Bife de chorizo", cantidad=3),
    medio=MedioConservacion.REFRIGERADA,
)
servicio.agregar_tarea(
    Tarea.crear(nombre="Sacar la basura", responsable=Persona.crear(nombre="Ana"))
)

# Al crear otro sistema para el mismo hogar se lee lo guardado.
otra_sesion = SistemaHogar(repositorio, hash_token("token-del-link"))
assert otra_sesion.get_tareas()[0].get_nombre() == "Sacar la basura"
```

Operaciones que guardan: `agregar_comida`, `quitar_comida`, `mover_comida`, `agregar_tarea`, `quitar_tarea`, `marcar_como_hecha`, `cambiar_estado_tarea`, `asignar_responsable`, `quitar_responsable`, `editar_tarea`, `agregar_aparato`, `renombrar_aparato` y `quitar_aparato`. Las de lectura (`get_estado`, `get_comidas`, `get_tareas`, `get_comidas_vencidas`) no guardan.

La regla es que **toda modificación pasa por el sistema**. Si alguien toma una comida o tarea devuelta y la muta directamente (`comida.aumentar_cantidad(2)`, por ejemplo), el cambio queda solo en memoria hasta que se llame a una operación del sistema. Si una operación falla, no se guarda nada; si falla el guardado, el error se propaga (`ErrorDeDatosGuardados`).

Ante un conflicto de versión, `SistemaHogar` recarga el estado, vuelve a aplicar la operación y reintenta hasta tres veces. Si no lo logra, lanza `ConflictoDeVersionError`; la API lo traduce a `409` y la web muestra el aviso. Por eso `agregar_comida` recibe una función que crea la comida: en cada intento la comida se crea de nuevo, porque la anterior ya quedó atada a un contenedor viejo.

## Web con plantillas

La web usa **Jinja2** y no tiene npm ni paso de build: FastAPI sirve el HTML ya armado. Los controladores de la web no leen ni guardan el estado por su cuenta: los cambios y las consultas pasan por el mismo `SistemaHogar` que usa la API; solo arman objetos del dominio con los datos de los formularios. Por eso una comida cargada en un formulario aparece en `GET /comidas` y una tarea creada por HTTP aparece en la página. Las rutas de la web están bajo `/web`; `/` muestra el inicio.

El diseño es propio, bajo el nombre **"casa cálida"**: fondo de lino con luces muy tenues, tarjetas claras, tipografía serif en los títulos y una paleta sobria (terracota para acciones, verde para la heladera y las tareas terminadas, azul apagado para el freezer, mostaza para "en curso"). Tiene **modo oscuro**: arranca siguiendo la preferencia del sistema, el botón ☾/☀ de la barra alterna los temas y la elección queda guardada en `localStorage`; `tema.js` se ejecuta antes que el CSS para que no haya parpadeo al cargar. Los efectos son deliberadamente tranquilos: apariciones escalonadas, botones con brillo y onda al apretarlos, badges con pulso y contadores que suben desde cero. La navegación entre páginas usa **View Transitions** cuando el navegador lo soporta (con deslizamiento lateral entre áreas y con el dedo en pantallas táctiles); donde no hay soporte, la navegación es la de siempre. Las fuentes se piden a Google Fonts y, si no hay conexión, caen a fuentes del sistema. Se respeta `prefers-reduced-motion`: quien lo pide ve todo sin animaciones.

- **Inicio** (`/web`): saludo con la fecha de hoy y el aviso de lo vencido («1 comida y 2 tareas vencidas» o «Todo al día»), con enlaces a comidas y tareas. Las burbujas muestran lo que está más cerca de vencer (comidas y tareas, al menos una de cada tipo), suben despacio en una columna con la lista repetida para que el viaje no tenga corte y se detienen al pasar el mouse; en el celular se apilan sin animación. Si no hay nada con fecha, quedan las tres tarjetas de siempre. Las tres tarjetas de números muestran comidas en frío, comidas en freezer y tareas pendientes; lo vencido se avisa en la barra («1 comida y 2 tareas vencidas» o «Todo al día»).
- **Comidas** (`/web/comidas`): todo el inventario agrupado por equipo, con su nombre, tipo de compartimientos y botón propio para agregar. Adentro de cada equipo hay un panel por compartimiento (Frío / Freezer) con tabla en computadora y tarjetas en el celular. Se puede buscar por nombre o tipo, filtrar por estado (Todas, Vencidas, Vence pronto, Fecha estimada) y filtrar por equipo sin recargar. Cada fila muestra el vencimiento en días (no la fecha exacta) y acciones para mover o quitar; los contadores se actualizan en el navegador. `?medio=refrigerada|congelada` y `?aparato=ID` también filtran del lado del servidor.
- **Equipos** (`/web/aparatos`): lista de heladeras y freezers con sus compartimientos y cantidad de comidas. El botón **Agregar equipo** abre una ventana con los campos y el botón de guardar a la vista; `?nuevo=1` la deja abierta sin JavaScript. Se puede renombrar y quitar un equipo vacío (nunca el último).
- **Tareas** (`/web/tareas`): tablero de tres columnas —Pendiente, En curso y Hecha—, con búsqueda, filtros, barra de progreso y tarjetas con responsable y fecha. Cada tarjeta se **arrastra** a otra columna para cambiar de estado (también con ← y → desde el teclado). Asignar o quitar responsable, editar y quitar están en el desplegable **Detalles**.
- **Bienvenida y compartir**: la primera vez se ve la bienvenida para crear un hogar (1 a 4 equipos) o unirse con link o código. En la cabecera de las páginas con hogar aparece **Compartir** con el link y los botones **Copiar link** y **Crear otro hogar**; si el link no abre un hogar se muestra la página de link no válido.

Los formularios siguen el patrón POST → redirección (`303`) → GET, así al recargar la página no se repite el alta. Si los datos están mal o el dominio rechaza la operación, se vuelve a mostrar la misma página con el mensaje y código `400`, sin guardar nada. Si otro guardado cambió el hogar y el reintento no alcanza, el mensaje es «Otra persona cambió el hogar. Recargá la página y probá de nuevo.». La excepción es mover una tarjeta del tablero con JavaScript: va por `fetch` al mismo endpoint `/web/tareas/estado` con la cabecera `X-OkaSan-Tablero: 1` y recibe JSON (`200` con el estado guardado, `400` con el detalle del error) en vez de una redirección; si falla la red, queda el formulario invisible como respaldo.

Hay dos scripts chicos: `tema.js` elige el tema antes del CSS; y `efectos.js` concentra el dictado, el arrastre del tablero, la búsqueda y los filtros, los botones de equipo, la ventana de equipos, el panel para compartir, la confirmación antes de quitar, los contadores, la onda de los botones y las transiciones. Ninguno es necesario para *leer* la página: si el JavaScript falla, los datos siguen funcionando y el alta de tareas y comidas sigue disponible. El HTML se renderiza en el servidor y cada cambio se confirma contra el mismo endpoint de siempre.

## Dictado por voz

El panel **Decilo y listo** convierte una frase en propuestas y no guarda nada hasta confirmar. Primero intenta un modelo de lenguaje; si no hay clave, no hay internet o la respuesta no sirve, usa el intérprete de reglas (`app/voz/parser.py`), que funciona sin conexión. Las propuestas pueden ser agregar comida, agregar tarea, mover comida o marcar una tarea como hecha; una frase puede traer varias acciones.

El intérprete de reglas entiende números, fracciones, medios, alimentos y fechas relativas («mañana», «el viernes», «en tres días»). `app/voz/modelos.py` define `Propuesta`, que es válida por sí misma: si una acción no tiene los datos que necesita (por ejemplo, mover sin destino), falla al construirse y no llega a la vista previa. El campo de la frase admite hasta 300 caracteres (`LONGITUD_MAXIMA_DE_FRASE`).

El modelo es opcional y usa el plan gratis de Groq, que no pide tarjeta. Se activa con `VOZ_IA_CLAVE`; `VOZ_IA_URL` y `VOZ_IA_MODELO` permiten apuntar a otro proveedor compatible con OpenAI (por defecto `https://api.groq.com/openai/v1/chat/completions` y `openai/gpt-oss-20b`). La clave queda solo en el servidor (en Render, *Environment*; en local, `backend/.env`). La frase se manda a ese servicio para interpretarla; no se manda nada del hogar. El pedido espera hasta 8 segundos y la respuesta se valida antes de mostrarla. Si el cupo gratuito se agota (`429`), el dictado sigue con las reglas y avisa que el modelo llegó a su límite.

El dictado usa el micrófono del navegador, y el navegador solo lo da en una dirección segura: `https://` o `localhost`. Abierta por `http://` desde otra computadora, la página no puede pedir el permiso. Cuando el permiso está negado, la web dice qué tocar (el candado al lado de la dirección) en lugar de dejar un aviso sin salida. Si el navegador no reconoce voz, queda el campo de texto para escribir la frase.

## Pruebas y calidad

Los tests viven en `backend/tests/` y cubren el dominio, la persistencia (JSON y Supabase simulado), el sistema de aplicación con conflictos de versión, la API, la web, los hogares y el dictado. La integración continua de GitHub Actions corre `ruff check .` y `pytest` con cobertura de `app/` en cada push y pull request; el trabajo falla si la cobertura baja del 95 %. Las instrucciones están en [despliegue.md](despliegue.md).

## Próximos pasos

- Consumir una parte de una comida y editar nombre, cantidad o fecha.
- Lotes con fecha propia dentro de una misma comida.
- Límites de largo de datos y de cantidad de pedidos por hogar o IP.
- Errores 500 sin datos internos y con un código corto para buscarlos en el log.
- Medir la calidad del dictado con IA frente al intérprete de reglas.
- Dividir `efectos.js` y `estilos.css` por tema.
- Si hace falta, agregar login o normalizar el `jsonb` en tablas, sin tocar el dominio.
- Usar un id propio para tareas y comidas: hoy se identifican por nombre.
