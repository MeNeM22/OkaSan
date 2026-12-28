# API HTTP y rutas web

`app/controladores/api/` expone el sistema con FastAPI, separado por área: salud y estado, comidas, tareas y voz. `app/programa.py` compone la aplicación: `crear_app(servicio)` inyecta un hogar fijo (útil en los tests); `crear_app_con_hogares(repositorio)` es la app real y usa `app/controladores/sesion.py` para elegir el hogar de cada request. `app/main.py` solo arranca uvicorn con el repositorio JSON o Supabase según las variables de entorno.

## Hogar y autenticación

La API acepta el hogar por `?hogar=TOKEN` o por la cookie `okasan_hogar`. El link gana sobre la cookie. El hogar tiene que existir:

- Sin hogar (ni link ni cookie): `401` con `{"detail": "Falta el hogar. Entrá con el link que te compartieron."}`, sin crear nada ni fijar cookie.
- Token con formato inválido: `400` con `{"detail": "Este link de hogar no es válido. Pedí uno nuevo."}`.
- Token válido pero de un hogar inexistente: `404`. Si venía en la cookie, además se borra.
- Los hogares se crean solo desde la web (`POST /web/nuevo`); la API no crea hogares.
- Las mismas reglas valen para `/voz/interpretar`.
- `/health`, `/docs`, `/redoc`, `/openapi.json` y `/web/estatico/*` están abiertos sin hogar.
- Para atender un pedido se lee el estado una sola vez: la validación del hogar y el trabajo del request usan la misma instancia de `SistemaHogar`.

Dos personas con el mismo link ven el mismo estado. Los guardados usan control de concurrencia optimista: si dos guardan a la vez, el segundo recarga, vuelve a aplicar la operación y reintenta hasta tres veces. Si no lo logra, la API responde `409` con `{"detalle": "Otra persona cambió el hogar. Recargá la página y probá de nuevo."}` y no pisa nada.

## Endpoints de la API

| Método | Ruta | Qué hace |
| --- | --- | --- |
| `GET` | `/health` | Chequeo simple: devuelve `{"status": "ok"}` |
| `GET` | `/estado` | Vista plana del hogar: `version`, `heladera`, `freezer` y `tareas` |
| `GET` | `/comidas?medio=refrigerada` | Comidas de un contenedor (`refrigerada` / `congelada`), ordenadas por vencimiento; acepta `aparato` |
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
| `POST` | `/voz/interpretar` | Interpreta una frase y devuelve propuestas sin guardar nada |

`version` en `GET /estado` es la versión de la respuesta pública (`VERSION_RESPUESTA = 2`), separada del formato interno que se guarda.

### Comidas

`POST /comidas` acepta:

```json
{"nombre": "Merluza", "cantidad": 1, "medio": "congelada", "tipo": "pescado", "origen": "mar"}
```

Campos: `nombre`, `cantidad` (entero mayor que 0), `unidad` (`unidades` por defecto, o `gramos`), `medio` (`refrigerada` o `congelada`), `aparato` (id opcional; si falta se usa el primer equipo con ese compartimiento), `fecha_vencimiento` (`AAAA-MM-DD` o `null`; si falta se estima según el tipo y el medio), `tipo` (`carne`, `pescado`, `pasta`, `lacteo`, `fruta`, `verdura` u `otro`) y los datos extra `origen` (pescado) o `temporada` (fruta y verdura).

`POST /comidas/mover` recibe `nombre`, `desde`, `hacia` y `aparato` opcional. El movimiento es entre frío y freezer del mismo equipo: `aparato` elige el equipo y, si falta, se usa el primero que tenga el compartimiento de origen; nunca cruza de un equipo a otro. Si el destino ya tiene esa comida con otra unidad o tipo, responde `409` y no mueve nada. `DELETE /comidas/{nombre}` recibe `medio` y `aparato` opcional.

Las respuestas de comida incluyen `dias_para_vencer` (negativo si ya venció, `null` si no tiene fecha). Las de tarea incluyen los mismos días y el responsable como nombre o `null`.

### Tareas

`POST /tareas` acepta:

```json
{"nombre": "Lavar los platos", "responsable": "Ana", "fecha_limite": "2026-12-28", "estado": "pendiente"}
```

`responsable`, `fecha_limite` y `estado` son opcionales (`estado` por defecto `pendiente`). `PATCH /tareas/{nombre}/estado` recibe `{"estado": "en_curso"}`; `PUT /tareas/{nombre}/responsable` recibe `{"nombre": "Ana"}`.

### Voz

`POST /voz/interpretar` recibe `texto` (entre 1 y 300 caracteres) y, opcionalmente, `hoy` en formato `AAAA-MM-DD`; si falta, se usa la fecha de Argentina.

```json
{"texto": "2 manzanas en la heladera y comprar detergente para Ana"}
```

Respuesta real con el intérprete de reglas o con IA (el texto de `propuestas` depende del motor):

```json
{
  "texto": "2 manzanas en la heladera y comprar detergente para Ana",
  "hoy": "2026-12-28",
  "motor": "ia",
  "aviso": null,
  "propuestas": [
    {
      "accion": "agregar_comida",
      "nombre": "Manzana",
      "cantidad": 2,
      "medio": "refrigerada",
      "tipo": "fruta",
      "fecha_limite": null,
      "responsable": null,
      "desde": null,
      "hacia": null,
      "avisos": []
    },
    {
      "accion": "agregar_tarea",
      "nombre": "Comprar detergente",
      "cantidad": null,
      "medio": null,
      "tipo": null,
      "fecha_limite": null,
      "responsable": "Ana",
      "desde": null,
      "hacia": null,
      "avisos": []
    }
  ],
  "detalle": null
}
```

- `motor` es `"ia"` cuando respondió el modelo y `"reglas"` cuando se usó el intérprete local.
- `aviso` trae un texto si el modelo gratuito se quedó sin cupo y se siguió con reglas; si no, es `null`.
- `detalle` trae una ayuda cuando no hubo propuestas.
- Las acciones posibles son `agregar_comida`, `agregar_tarea`, `mover_comida` y `marcar_hecha`. La ruta no guarda nada: confirmar cada propuesta es un pedido aparte a los endpoints de comidas o tareas.

Para usar el modelo hace falta `VOZ_IA_CLAVE` en el entorno; `VOZ_IA_URL` y `VOZ_IA_MODELO` son opcionales. Sin clave, o si el servicio falla, responde con las reglas.

## Errores

| Código | Cuándo |
| --- | --- |
| `400` | Link malformado, error de dominio o dato rechazado por las reglas |
| `401` | La API recibió un pedido sin hogar |
| `404` | Hogar inexistente, o comida/tarea que no se encontró |
| `409` | Conflicto: nombre duplicado, comida en uso, tipo o unidad distinta, u otro guardado simultáneo |
| `422` | El cuerpo no cumple el esquema (por ejemplo, cantidad 0) |
| `500` | Fallo al leer o guardar los datos |

Los errores de dominio se traducen a `404`, `409` o `400`; los datos inválidos del cuerpo dan `422` y un fallo de guardado da `500`. Las fechas se envían como `YYYY-MM-DD`. Si el archivo guardado está roto, el sistema falla al arrancar en vez de empezar vacío y sobrescribirlo.

## Rutas web

| Método | Ruta | Qué hace |
| --- | --- | --- |
| `GET` | `/` y `/web` | Inicio; sin hogar muestra la bienvenida; con `?hogar=TOKEN` abre ese hogar y guarda la cookie |
| `GET`/`POST` | `/web/nuevo` | Pide cuántos equipos y crea un hogar vacío; redirige a `/web` |
| `POST` | `/web/unirse` | Une al hogar del link o código recibido; si no existe, muestra el error |
| `GET` | `/web/comidas` | Inventario agrupado por equipo; `?medio=refrigerada|congelada` y `?aparato=ID` filtran |
| `GET`/`POST` | `/web/comidas/nueva` | Formulario y alta de comida |
| `POST` | `/web/comidas/mover` | Mueve una comida entre frío y freezer del mismo equipo |
| `POST` | `/web/comidas/quitar` | Quita una comida |
| `GET` | `/web/aparatos` | Lista de equipos; `?nuevo=1` abre la ventana de agregar |
| `POST` | `/web/aparatos/nueva` | Agrega un equipo |
| `POST` | `/web/aparatos/renombrar` | Renombra un equipo |
| `POST` | `/web/aparatos/quitar` | Quita un equipo vacío |
| `GET` | `/web/tareas` | Tablero de tareas en 3 columnas: Pendiente, En curso y Hecha |
| `GET`/`POST` | `/web/tareas/nueva` | Formulario y alta de tarea |
| `POST` | `/web/tareas/estado` | Cambia el estado; con `X-OkaSan-Tablero: 1` responde `{"nombre": ..., "estado": ...}` en JSON |
| `POST` | `/web/tareas/responsable` | Asigna o quita responsable |
| `POST` | `/web/tareas/editar` | Cambia nombre, responsable y fecha límite |
| `POST` | `/web/tareas/quitar` | Quita una tarea |
| `GET` | `/web/estatico/*` | CSS y JavaScript de la web |

Detalles de la web:

- Un link malformado (`400`) o de un hogar inexistente (`404`) muestra la página de link no válido con la opción de crear otro hogar.
- Una cookie de un hogar inexistente se borra y se muestra la bienvenida; una página privada redirige a `/web`.
- Los formularios usan POST → redirección `303` → GET. Si los datos están mal o el dominio rechaza la operación, se vuelve a mostrar la misma página con el mensaje y código `400`, sin guardar nada. Si otro guardado cambió el hogar y el reintento no alcanza, se muestra «Otra persona cambió el hogar. Recargá la página y probá de nuevo.».
- El tablero de tareas mueve tarjetas con `fetch` al mismo endpoint `/web/tareas/estado`, con la cabecera `X-OkaSan-Tablero: 1`; responde JSON (`200` con el estado guardado, `400` con `{"detalle": ...}`) en vez de una redirección. Si falla la red o el JavaScript no está, queda el formulario como respaldo.

El detalle del diseño y del comportamiento de cada página está en [arquitectura.md](arquitectura.md).
