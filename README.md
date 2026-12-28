# OkaSan

[![Tests](https://github.com/MeNeM22/OkaSan/actions/workflows/tests.yml/badge.svg)](https://github.com/MeNeM22/OkaSan/actions/workflows/tests.yml)

Aplicación de gestión del hogar: inventario de heladeras y tareas del hogar. Se construye por partes, empezando por el dominio.

## Estado actual

Fase 1: **dominio + persistencia en JSON (o Supabase en producción) + sistema de aplicación + API HTTP + web con plantillas**. Las reglas viven en objetos Python, un repositorio guarda el estado, un sistema coordina carga y guardado, controladores HTTP y web exponen todo; se prueba con pytest.

```
render.yaml                 # blueprint para Render
backend/
  app/
    main.py                 # punto de entrada de uvicorn
    programa.py             # composition root: repositorio, API y web
    domain/                 # reglas del hogar, sin frameworks ni persistencia
      estado.py             # foto del hogar: equipos, heladera, freezer y tareas
      errores.py            # errores compartidos del dominio
      nombres.py            # normalizar_nombre(), regla compartida de búsqueda
      vencimientos.py       # días restantes y orden compartido
      hogar_id.py           # validación del id persistido (hash del token)
      puertos/
        repositorio_estado.py # contrato de guardado
      comidas/              # la comida y sus tipos, separada de los contenedores
        comida.py
        tipo_comida.py
        conservacion.py     # plazos en heladera y freezer, con fuentes
        fabrica.py          # única fábrica de comidas por tipo
        carne.py
        pescado.py
        fruta.py
        verdura.py
        pasta.py
        lacteo.py
      contenedor_comida.py  # lógica compartida de heladera y freezer
      heladera.py           # contenedor refrigerado
      freezer.py            # contenedor congelado
      tareas/
        persona.py
        tarea.py
        lista_tareas.py
    sistemas/
      sistema_hogar.py      # carga al arrancar y guarda cada cambio
    adaptadores/            # implementaciones de entrada/salida
      mapper.py             # dominio <-> datos simples para guardar
      guardado.py           # validación y serialización común a los repositorios
      repositorio_json.py   # un archivo JSON por hogar
      repositorio_supabase.py # una fila por hogar en Postgres
      identidad.py          # token del link, hash y validación
      errores.py            # errores de guardado, separados del dominio
    controladores/          # entrada HTTP y web
      sesion.py             # elige el hogar de cada request y fija la cookie
      presentacion.py       # datos públicos que comparten API y web
      api/
        salud.py            # /health y /estado
        comidas.py
        tareas.py
        voz.py
        esquemas.py         # modelos de entrada
        errores.py          # errores de dominio -> códigos HTTP
        presentacion.py     # respuestas con dias_para_vencer
      web/
        inicio.py           # inicio y raíz del sitio
        bienvenida.py       # crear hogar y unirse con un código
        comidas.py
        tareas.py
        aparatos.py
        formularios.py      # lectura de formularios
        fechas_texto.py     # fechas legibles
        presentacion.py     # etiquetas y vistas de plantilla
        comun.py            # plantillas, estáticos y helpers de render
        estatico/           # CSS y JS de la web
        plantillas/         # layout, bienvenida, inicio, comidas, tareas y link inválido
  tests/
    test_nombres.py
    test_comida.py
    test_subclases.py
    test_heladera.py
    test_freezer.py
    test_persona.py
    test_tarea.py
    test_lista_tareas.py
    test_vencimientos.py
    test_estado.py
    test_invariantes.py
    test_persistencia.py
    test_sistema_hogar.py
    test_fabricas_comida.py
    test_http.py
    test_web.py
    test_arranque.py        # app.main arranca con repositorio y resuelve hogar
    test_repositorio_supabase.py
    test_hogares.py         # token, validación y hash
    test_hogares_http.py    # bienvenida, link, cookie y aislamiento entre hogares
  migraciones/
    001_estado.sql          # tabla estado en Supabase
    002_hogares.sql         # columna hogar, única por fila
    003_hogares_id.sql      # id automático (antes estaba fijo en 1)
  scripts/
    migrar_a_supabase.py    # pasa datos.json a Supabase
  .env.example              # plantilla de DATABASE_URL
```

El dominio no importa frameworks ni persistencia. El sistema de aplicación solo conoce el puerto `RepositorioEstado`, que guarda **el estado de un hogar identificado por su hash**; JSON y Supabase son adaptadores intercambiables sin tocar las reglas. `app/programa.py` es el único lugar que arma la aplicación y elige el repositorio. Los errores de dominio se traducen afuera, en los controladores HTTP y web.

## Objetos siempre válidos

Ningún objeto se puede crear en un estado inválido: la validación vive en `__post_init__` de cada clase, así que da lo mismo usar el constructor directo, `crear()` o `restaurar()`. Los mutadores validan antes de cambiar nada: una operación rechazada deja el objeto como estaba.

Cada problema tiene su error de dominio: `NombreInvalidoError`, `CantidadInvalidaError`, `FechaVencimientoInvalidaError`, `FechaEstimadaInvalidaError`, `DatoOpcionalInvalidoError`, `ObjetoInvalidoError`, `EstadoInvalidoError`, `FechaLimiteInvalidaError` y `ResponsableInvalidoError`, entre otros. `_tipo` y `_fecha_es_estimada` son derivados: no se pueden pasar al constructor para que nadie falsifique el tipo de una comida.

Los contenedores exigen comidas reales, la lista exige tareas reales y `Estado` exige heladera, freezer y lista de tareas correctas. El sistema exige un repositorio que cumpla `RepositorioEstado`, un `hogar_id` válido (hash SHA-256 del token del link) y que `cargar(hogar_id)` devuelva un `Estado` o `None`. La fábrica de `app/domain/comidas/fabrica.py` es la única que decide qué clase concreta corresponde a cada `TipoComida`; la API y la web la usan por igual.

## Modelo: comida

`Comida` es mutable y tiene:

- `get_nombre()`, `get_fecha_vencimiento()`, `get_cantidad()`, `get_tipo()`
- `get_fecha_es_estimada()`: indica si el vencimiento lo calculó el sistema o lo puso el usuario.
- `get_dias_conservacion_recomendados()` y `get_meses_conservacion_recomendados()`.
- `get_plazo_conservacion(medio)`: días o meses según `MedioConservacion`.
- `aumentar_cantidad(cantidad)`: suma unidades **sobre la misma comida**.
- `esta_vencida(fecha_actual=None)`
- `dias_para_vencer(fecha_actual=None)`: días que faltan; negativo si ya venció, `None` si no tiene fecha.
- `combinar_con(otra_comida)`: suma cantidades, conserva la fecha más próxima y exige mismo nombre y tipo (`ComidasDistintasError` si no).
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

Los plazos y sus fuentes (USDA FSIS, FoodSafety.gov, FoodKeeper y NCHFP) están en `backend/app/domain/comidas/conservacion.py`. Son orientativos: no reemplazan el control visual del alimento. En freezer son plazos de **calidad**, no de seguridad: congelado a -18 °C el alimento sigue siendo seguro mientras no se descongele.

## Modelo: heladera y freezer

`ContenedorComida` es la base compartida: guarda comida, suma cantidades si el nombre ya existe, busca ignorando mayúsculas y espacios, quita y traslada. `Heladera` y `Freezer` solo definen su `medio` y con eso recalculan el vencimiento estimado al agregar.

Ambos ofrecen:

- `agregar_comida(comida)`
- `get_comidas()` (copia), `get_comidas_ordenadas_por_vencimiento()` (vencen antes primero, sin fecha al final), `get_comida_por_nombre(nombre)`, `quitar_comida(nombre)`
- `mover_comida(nombre, destino)`: quita la comida de este contenedor y la guarda en el otro, recalculando la fecha estimada. Si el destino ya tiene esa comida, suma la cantidad; si el tipo choca, falla sin perderla.

Una comida pertenece a un solo contenedor: agregar el mismo objeto dos veces o a otro contenedor falla con `ComidaEnUsoError`. Para cambiarla de medio se usa `mover_comida()`. Al combinar, la comida entrante no se modifica: solo cambia la que ya estaba guardada. Si se mueve a un contenedor que ya tiene esa comida, la fecha del medio anterior se recalcula antes de combinar, para que no aparezca una fecha de heladera en el freezer.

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

`Persona` es alguien del hogar con `get_nombre()` validado. Todavía no es un usuario con login.

`Tarea` es mutable y tiene:

- `get_nombre()`, `get_estado()`, `get_responsable()`, `get_fecha_limite()`
- `cambiar_estado(estado)`: `EstadoTarea` es `PENDIENTE`, `EN_CURSO` o `HECHA` (por defecto `PENDIENTE`).
- `asignar_responsable(persona)` y `quitar_responsable()`. El responsable debe ser una `Persona`; si se pasa otro tipo se lanza `ResponsableInvalidoError`.
- `esta_vencida(fecha_actual=None)`: compara la `fecha_limite`; el día del vencimiento cuenta como válido. Una tarea `HECHA` nunca se considera vencida, aunque se haya terminado tarde. Sin fecha límite devuelve `False`.
- `dias_para_vencer(fecha_actual=None)`: igual que en las comidas, días que faltan; negativo si ya pasó, `None` si no tiene fecha.

La `fecha_limite` debe ser un `date` (o `None`); si se pasa otro tipo se lanza `FechaLimiteInvalidaError`.

`ListaDeTareas` ofrece:

- `agregar_tarea(tarea)`: dos tareas con el mismo nombre no se permiten (`TareaYaExisteError`).
- `get_tareas()`, `get_tareas_ordenadas_por_vencimiento()`, `get_tarea_por_nombre(nombre)`, `tareas_pendientes()`.
- `get_tareas_por_estado(estado)`: acepta un `EstadoTarea` o su texto; un estado desconocido falla con `EstadoInvalidoError`.
- `tareas_vencidas(fecha_actual=None)`: sin hacer y con la fecha límite ya pasada.
- `tareas_proximas(fecha_actual=None)`: sin hacer y con vencimiento entre hoy y hoy + `DIAS_PARA_PROXIMAS` (7 días, constante en `lista_tareas.py`). Las vencidas quedan fuera.
- `get_tareas_por_responsable(persona)`: compara por nombre, porque `Persona` todavía no tiene identificador.
- `marcar_como_hecha(nombre)`: cambia el estado de la misma tarea.
- `quitar_tarea(nombre)`.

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

## Vencimientos visibles y ordenados

`app/domain/vencimientos.py` concentra la regla: `dias_restantes()` calcula los días (negativo si ya pasó) y `ordenar_por_vencimiento()` devuelve una copia con fecha primero, de la más próxima a la más lejana, y sin fecha al final. Comidas y tareas exponen `dias_para_vencer()` y cada contenedor tiene su método de orden; las listas originales no se modifican.

Tanto la API (`GET /comidas`, `GET /tareas` y sus filtros) como la web usan esos métodos, así que el orden es el mismo en los dos lados. Las respuestas JSON incluyen `dias_para_vencer`. En la web, cada comida y cada tarea sin hacer muestra una etiqueta: **Vencida**, **Vence hoy**, **Vence en 1 día** o **Vence en N días**; sin fecha muestra **sin fecha**. Las tareas `HECHA` no muestran la etiqueta. Los días se calculan en el servidor con `date.today()`; no hay lógica de fechas en el navegador.

## Un link por hogar

No hay IP ni login. Un hogar es un token opaco de 22 caracteres que viaja en el link `/web?hogar=TOKEN`. Al abrirlo, el servidor guarda el token en una cookie `HttpOnly`, `SameSite=Lax` (y `Secure` en HTTPS) y redirige a `/web` sin el query, para que el token no quede en el historial ni se filtre por `Referer`.

- Si entrás a `/web` sin link y sin cookie, aparece la pantalla de bienvenida: podés **crear un hogar** o **unirte** pegando el link o el código de 22 caracteres que te compartieron. Todavía no se crea ni se guarda ningún hogar hasta que elegís.
- Si entrás con link, el link gana sobre la cookie que ya tuvieras.
- Al crear un hogar se guarda vacío en el acto, para que su código se pueda usar para unirse.
- La cookie solo recuerda el hogar en **ese navegador**: para compartirlo se usa el botón **Copiar link** que aparece en la web.
- **Crear otro hogar** genera un token nuevo y deja el anterior intacto, por si querés volver.
- En la base se guarda `sha256(token)`, nunca el token en claro: un volcado de la tabla no permite entrar.
- Un link malformado da un error amigable (`400`) con opción de crear otro hogar, nunca un `500`.
- Un código con formato válido pero sin hogar guardado también da un error amigable, para no abrir un hogar vacío por error.

La API usa las mismas reglas: acepta `?hogar=TOKEN` o la cookie. `/health` no necesita hogar. Dos personas con el mismo link ven el mismo estado; si editan al mismo tiempo, gana la última escritura.

## Persistencia

Cada hogar guarda su estado completo junto: heladera, freezer y lista de tareas. Es una sola fuente de verdad **por hogar**: un archivo `datos/<hash>.json` en local, o una fila `jsonb` en Supabase cuando se define `OKASAN_PERSISTENCIA=supabase`.

- `app/adaptadores/identidad.py` genera el token del link (`secrets.token_urlsafe(16)`) y lo convierte en un hash SHA-256. Ese hash es la clave de guardado: el token en claro nunca se persiste. `app/domain/hogar_id.py` valida el id guardado.
- `app/domain/puertos/repositorio_estado.py` define `RepositorioEstado` con `cargar(hogar_id)` y `guardar(estado, hogar_id)`. `cargar()` devuelve `None` si ese hogar todavía no tiene estado.
- `app/adaptadores/repositorio_json.py` implementa ese contrato con **un archivo por hogar**, nombrado con el hash. Escribe un temporal y recién después reemplaza el original, para no dejar un JSON a medias si se corta la escritura.
- `app/adaptadores/repositorio_supabase.py` implementa el mismo contrato con una tabla `estado` de **una fila por hogar** (columna `hogar`, única). Usa el pooler de transacciones con `prepare_threshold=None`, porque no admite prepared statements.
- `app/adaptadores/mapper.py` convierte dominio ↔ datos. Guarda `nombre`, `fecha_vencimiento`, `cantidad`, `tipo`, `fecha_es_estimada` y, según la clase, `origen` o `temporada`. Las tareas guardan el responsable como su **nombre** porque `Persona` todavía no tiene identificador.
- El puntero que tiene cada comida hacia su contenedor **no se guarda**: se reconstruye al cargar. Por eso `Comida.restaurar()` y `ContenedorComida.restaurar_comida()` respetan la fecha guardada en vez de volver a estimarla.
- El JSON incluye `"version": 2`. Si cambia el formato, se sube ese número y se rechazan los archivos viejos con `ErrorDeDatosGuardados`, en vez de leerlos mal.

Ejemplo:

```python
from app.domain.comidas import Carne
from app.domain.estado import Estado
from app.adaptadores.identidad import hash_token
from app.adaptadores.repositorio_json import RepositorioJson

hogar_id = hash_token("token-del-link")
repositorio = RepositorioJson("datos")
estado = repositorio.cargar(hogar_id) or Estado()
estado.heladera.agregar_comida(Carne.crear(nombre="Bife de chorizo", cantidad=3))
repositorio.guardar(estado, hogar_id)

otra_vez = repositorio.cargar(hogar_id)
assert otra_vez.heladera.get_comida_por_nombre("bife de chorizo").get_cantidad() == 3
```

## Sistema de aplicación

`SistemaHogar` es el punto de entrada para usar el hogar. Se crea con un repositorio y el `hogar_id` que atiende, **carga su estado al arrancar** (o empieza vacío si no hay nada guardado) y **guarda automáticamente después de cada cambio**. Quien lo usa no tiene que acordarse de llamar a `guardar()`; la única excepción es la creación de un hogar vacío, que llama a `guardar()` a propósito. `existe()` indica si al cargarlo ya había un estado guardado. En la app se crea uno por request, nunca uno global compartido.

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
    Carne.crear(nombre="Bife de chorizo", cantidad=3),
    medio=MedioConservacion.REFRIGERADA,
)
servicio.agregar_tarea(
    Tarea.crear(nombre="Sacar la basura", responsable=Persona.crear(nombre="Ana"))
)

# Al crear otro sistema para el mismo hogar se lee lo guardado.
otra_sesion = SistemaHogar(repositorio, hash_token("token-del-link"))
assert otra_sesion.get_tareas()[0].get_nombre() == "Sacar la basura"
```

Operaciones que guardan: `agregar_comida`, `quitar_comida`, `mover_comida`, `agregar_tarea`, `quitar_tarea`, `marcar_como_hecha`, `cambiar_estado_tarea`, `asignar_responsable` y `quitar_responsable`. Las de lectura (`get_estado`, `get_comidas`, `get_tareas`) no guardan.

La regla es que **toda modificación pasa por el sistema**. Si alguien toma una comida o tarea devuelta y la muta directamente (`comida.aumentar_cantidad(2)`, por ejemplo), el cambio queda solo en memoria hasta que se llame a una operación del sistema. Si una operación falla, no se guarda nada; si falla el guardado, el error se propaga (`ErrorDeDatosGuardados`).

## API HTTP

`app/controladores/api/` expone el sistema con FastAPI, separado por área: salud y estado, comidas, tareas y voz. `app/programa.py` compone la aplicación: `crear_app(servicio)` inyecta un hogar fijo (útil en los tests); `crear_app_con_hogares(repositorio)` es la app real y usa `app/controladores/sesion.py` para elegir el hogar de cada request. `app/main.py` solo arranca uvicorn con el repositorio JSON o Supabase según `OKASAN_PERSISTENCIA`.

Endpoints:

| Método | Ruta | Qué hace |
| --- | --- | --- |
| `GET` | `/health` | Chequeo simple: devuelve `{"status": "ok"}` |
| `GET` | `/estado` | Vista plana del hogar: `version`, `heladera`, `freezer` y `tareas` |
| `GET` | `/comidas?medio=refrigerada` | Comidas de un contenedor (`refrigerada` / `congelada`) |
| `POST` | `/comidas` | Agrega una comida |
| `POST` | `/comidas/mover` | Mueve una comida entre contenedores |
| `DELETE` | `/comidas/{nombre}?medio=...` | Quita una comida |
| `GET` | `/tareas` | Todas las tareas |
| `GET` | `/tareas/pendientes` | Solo `PENDIENTE` |
| `GET` | `/tareas/vencidas?fecha_actual=...` | Sin hacer y vencidas |
| `GET` | `/tareas/proximas?fecha_actual=...` | Sin hacer y próximas |
| `POST` | `/tareas` | Agrega una tarea |
| `PATCH` | `/tareas/{nombre}/estado` | Cambia el estado |
| `PUT` | `/tareas/{nombre}/responsable` | Asigna una persona por nombre |
| `DELETE` | `/tareas/{nombre}/responsable` | Quita el responsable |
| `DELETE` | `/tareas/{nombre}` | Quita la tarea |

Las fechas se envían como `YYYY-MM-DD`. Los errores de dominio se traducen a `404` (no encontrado), `409` (conflicto: duplicado, en uso o tipo distinto) y `400` (resto); los datos inválidos del cuerpo dan `422` y un fallo al guardar da `500`. Si el archivo guardado está roto, el sistema falla al arrancar en vez de empezar vacío y sobrescribirlo.

Ejemplo de comida:

```json
{"nombre": "Merluza", "cantidad": 1, "medio": "congelada", "tipo": "pescado", "origen": "mar"}
```

## Web con plantillas

La página sigue el patrón de vistas de Lima, pero con **Jinja2**, el equivalente de Handlebars en Python: `{{ variable }}`, `{% if %}`, `{% for %}` y `{% extends %}` en vez de `{{#if}}`, `{{#each}}` y `layout.hbs`. No hay npm ni build: FastAPI sirve el HTML ya armado.

El diseño es propio, bajo el nombre **"casa cálida"**: fondo de lino con luces muy tenues, tarjetas claras, tipografía serif en los títulos y una paleta sobria (terracota para acciones, verde para la heladera y las tareas terminadas, azul apagado para el freezer, mostaza para "en curso"). Tiene **modo oscuro**: arranca siguiendo la preferencia del sistema, el botón ☾/☀ de la barra alterna los temas y la elección queda guardada en `localStorage`; `tema.js` se ejecuta antes que el CSS para que no haya parpadeo al cargar. Los efectos son deliberadamente tranquilos: apariciones escalonadas, botones con brillo y onda al apretarlos, badges con pulso y contadores que suben desde cero. La navegación entre páginas usa **View Transitions** cuando el navegador lo soporta: la barra superior queda fija y el contenido entra con un fundido y un desplazamiento mínimo; donde no hay soporte, la navegación es la de siempre. Todo está en `app/controladores/web/estatico/estilos.css`; las plantillas solo eligen clases. Las fuentes se piden a Google Fonts y, si no hay conexión, caen a fuentes del sistema. Se respeta `prefers-reduced-motion`: quien lo pide ve todo sin animaciones.

La página de comidas abre con una **portada simple**: un título, una breve explicación y dos botones, **Heladera** y **Freezer**, que llevan a `/web/comidas?medio=refrigerada` o `?medio=congelada`. Desde ahí se ve la lista de ese medio y se puede volver a elegir compartimiento con **← Elegir compartimiento**. No hay canvas, WebGL ni dependencias externas: la navegación es HTML normal, así que funciona igual con o sin JavaScript.

La web **no toca el repositorio ni el dominio**: sus controladores llaman al mismo `SistemaHogar` que usa la API. Por eso una comida cargada en un formulario aparece en `GET /comidas` y una tarea creada por HTTP aparece en la página. Las rutas de la web están bajo `/web` para no pisar los endpoints JSON; `/` muestra el inicio. La primera vez que alguien entra sin link ni cookie ve la **bienvenida**, donde puede crear un hogar o unirse con el link/código que le pasaron. En la cabecera de las páginas con hogar aparece el link para compartir con un botón **Copiar link** y otro **Crear otro hogar**; si el link es inválido se muestra una página con la opción de crear uno nuevo.

| Método | Ruta | Qué hace |
| --- | --- | --- |
| `GET` | `/` y `/web` | Inicio; sin hogar muestra la bienvenida; con `?hogar=TOKEN` abre ese hogar |
| `GET`/`POST` | `/web/nuevo` | Crea un hogar vacío y redirige a `/web` |
| `POST` | `/web/unirse` | Une al hogar del link o código recibido; si no existe, muestra el error |
| `GET` | `/web/comidas` | Portada simple para elegir heladera o freezer; `?medio=refrigerada` o `?medio=congelada` muestra la lista de ese medio |
| `GET` | `/web/comidas/nueva` | Formulario de alta |
| `POST` | `/web/comidas/nueva` | Agrega una comida |
| `POST` | `/web/comidas/mover` | Mueve una comida entre medios |
| `POST` | `/web/comidas/quitar` | Quita una comida |
| `GET` | `/web/tareas` | Tablero de tareas en 3 columnas: Pendiente, En curso y Hecha |
| `GET` | `/web/tareas/nueva` | Formulario de alta |
| `POST` | `/web/tareas/nueva` | Agrega una tarea |
| `POST` | `/web/tareas/estado` | Cambia el estado |
| `POST` | `/web/tareas/responsable` | Asigna o quita responsable |
| `POST` | `/web/tareas/quitar` | Quita una tarea |

`/web/tareas` es un **tablero de tres columnas**, una por estado (`pendiente`, `en_curso`, `hecha`), parecido a un issue board. Las columnas quedan siempre una al lado de la otra; en pantallas chicas el tablero se desplaza horizontalmente. Cada tarjeta muestra responsable y fecha y se **arrastra** a otra columna para cambiar de estado (también se puede usar ← y → con el teclado). Asignar o quitar responsable y quitar la tarea están dentro del desplegable **Detalles** de la misma tarjeta, para que el tablero quede limpio. No hay botones de movimiento: al soltar (o al apretar ←/→) la tarjeta se mueve en el acto, sin repetir la animación de entrada de la carga inicial, y `efectos.js` hace un `fetch` al mismo endpoint `/web/tareas/estado` con la cabecera `X-OkaSan-Tablero: 1`. El controlador responde JSON (`200` con el estado guardado, `400` con el detalle del error) en vez de un `303`. Los contadores y el cartel *Nada por acá* se actualizan solos; si el servidor rechaza el cambio, la tarjeta vuelve a su columna y se muestra el aviso. Si falla la red, queda el formulario invisible como respaldo: se hace el POST de siempre y la página se recarga como antes. El controlador agrupa las tareas con el mismo `EstadoTarea` que usa la API, así no hay estados duplicados ni magia en la plantilla.

Los formularios siguen el patrón POST → redirección (`303`) → GET, así al recargar la página no se repite el alta. Si los datos están mal o el dominio rechaza la operación, se vuelve a mostrar la misma página con el mensaje y código `400`, sin guardar nada. La única excepción es mover una tarjeta desde el tablero con JavaScript: va por `fetch`, recibe JSON y no redirige, para que la página no se refresque. Sin JS, ese mismo movimiento sigue siendo un POST con redirección.

Hay dos scripts chicos: `formularios.js`, que hace que **Enter pase al siguiente campo vacío** en vez de enviar el formulario (cuando ya no queda ninguno, envía como siempre); y `efectos.js`, que muestra u oculta `origen` y `temporada`, anima los contadores, dibuja la fecha de hoy, genera la onda de los botones y permite arrastrar las tarjetas del tablero. Ninguno es necesario para *leer* la página: si el JS falla, los datos siguen funcionando y el alta de tareas y comidas sigue disponible. Solamente el tablero usa `fetch` para mover tarjetas; no guarda estado de dominio en el navegador: el HTML se renderiza en el servidor y cada cambio se confirma con el mismo endpoint de siempre.

## Dictado por voz

El panel **Decilo y listo** convierte una frase en propuestas y no guarda nada hasta confirmar. Primero intenta un modelo de lenguaje; si no hay clave, no hay internet o la respuesta no sirve, usa el intérprete de reglas (`app/voz/parser.py`), que funciona sin conexión.

El dictado usa el micrófono del navegador, y el navegador solo lo da en una dirección segura: `https://` o `localhost`. Abierta por `http://` desde otra computadora, la página no puede pedir el permiso. Cuando el permiso está negado, la web dice qué tocar (el candado al lado de la dirección) en lugar de dejar un aviso sin salida.

El modelo es opcional y usa el plan gratis de Groq, que no pide tarjeta. Se activa con `VOZ_IA_CLAVE`; `VOZ_IA_URL` y `VOZ_IA_MODELO` permiten apuntar a otro proveedor compatible con OpenAI. La clave queda solo en el servidor (en Render, *Environment*; en local, `backend/.env`). La frase se manda a ese servicio para interpretarla; no se manda nada del hogar.

## Cómo correrlo

Desde `backend/`:

```bash
uv sync
uv run pytest -q
uv run ruff check .

# Servidor HTTP (OKASAN_DATOS elige la carpeta con un JSON por hogar)
uv run uvicorn app.main:app --reload
```

La web queda en `http://127.0.0.1:8000/` (o `/web`) y la documentación interactiva de la API en `http://127.0.0.1:8000/docs`. Al entrar por primera vez aparece la bienvenida para crear un hogar o unirse con un código; al crear uno, la web muestra el link para compartirlo.

## Poner la página en internet

Supabase conserva los datos y Render corre la app; el navegador sigue hablando solo con FastAPI. El desarrollo local no cambia: si no se define `OKASAN_PERSISTENCIA`, se usa `datos.json` como siempre.

1. Crear un proyecto en Supabase y ejecutar en el SQL Editor `backend/migraciones/001_estado.sql`, `002_hogares.sql` (columna `hogar`, única por fila) y `003_hogares_id.sql` (id automático: la tabla original solo admitía `id = 1`).
2. Copiar la cadena de conexión **Transaction pooler** (PostgreSQL, puerto `6543`).
3. En Render, crear un *Web Service* conectado a `MeNeM22/OkaSan`. El repo incluye `render.yaml` con el build y el arranque; solo hay que cargar `DATABASE_URL` en *Environment*.
4. Si hace falta pasar un `datos.json` viejo a un hogar, hacerlo una sola vez desde `backend/` con la misma `DATABASE_URL` y un token elegido para ese hogar:

```bash
uv run python -m scripts.migrar_a_supabase <token-del-hogar>
```

   El link de ese hogar será `https://TU-URL/web?hogar=<token>`. Sin ese paso, la app arranca con hogares vacíos.

5. Abrir la URL de Render: aparece la bienvenida. Elegí **Crear hogar** y la web muestra el link para compartirlo con la familia. Cada hogar tiene su propio link y su propio estado.

Cualquiera con el link de un hogar puede cargar o borrar **los datos de ese hogar**; los demás no se ven afectados. No hay login: el link es la credencial, así que conviene tratarlo como tal.

## Después

1. Si hace falta, agregar login o normalizar el `jsonb` en tablas, sin tocar el dominio.
