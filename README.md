# OkaSan

Aplicación de gestión del hogar: inventario de heladeras, tareas del hogar y calendario familiar. Se construye por partes, empezando por el dominio.

## Estado actual

Fase 1: **solo dominio**. No hay API, base de datos ni interfaz. Todo vive en objetos Python y se prueba con pytest.

```
backend/
  app/
    domain/
      errores.py            # errores compartidos del dominio
      nombres.py            # normalizar_nombre(), regla compartida de búsqueda
      comidas/              # la comida y sus tipos, separada de los contenedores
        comida.py
        tipo_comida.py
        conservacion.py     # plazos en heladera y freezer, con fuentes
        carne.py
        pescado.py
        fruta.py
        verdura.py
      contenedor_comida.py  # lógica compartida de heladera y freezer
      heladera.py           # contenedor refrigerado
      freezer.py            # contenedor congelado
      tareas/
        persona.py
        tarea.py
        lista_tareas.py
  tests/
    test_comida.py
    test_subclases.py
    test_heladera.py
    test_freezer.py
    test_persona.py
    test_tarea.py
    test_lista_tareas.py
```

El dominio no importa frameworks ni persistencia. Cuando se agregue una interfaz, los errores de dominio se traducirán afuera (en un adaptador HTTP, por ejemplo).

## Modelo: comida

`Comida` es mutable y tiene:

- `get_nombre()`, `get_fecha_vencimiento()`, `get_cantidad()`, `get_tipo()`
- `get_fecha_es_estimada()`: indica si el vencimiento lo calculó el sistema o lo puso el usuario.
- `get_dias_conservacion_recomendados()` y `get_meses_conservacion_recomendados()`.
- `get_plazo_conservacion(medio)`: días o meses según `MedioConservacion`.
- `aumentar_cantidad(cantidad)`: suma unidades **sobre la misma comida**.
- `esta_vencida(fecha_actual=None)`
- `combinar_con(otra_comida)`: suma cantidades, conserva la fecha más próxima y exige mismo nombre y tipo (`ComidasDistintasError` si no).
- `actualizar_vencimiento_estimado(medio)`: recalcula la fecha **solo si era estimada**; nunca cambia una fecha puesta por el usuario.

Las clases hijas fijan su `tipo` automáticamente y no hace falta pasarlo:

| Clase | Dato propio | Heladera | Freezer |
| --- | --- | --- | --- |
| `Carne` | — | 3 días | 4 meses |
| `Pescado` | `get_origen()` | 1 día | 3 meses |
| `Fruta` | `get_temporada()` | 7 días | 8 meses |
| `Verdura` | `get_temporada()` | 5 días | 8 meses |

Los plazos y sus fuentes (USDA FSIS, FoodSafety.gov, FoodKeeper y NCHFP) están en `backend/app/domain/comidas/conservacion.py`. Son orientativos: no reemplazan el control visual del alimento. En freezer son plazos de **calidad**, no de seguridad: congelado a -18 °C el alimento sigue siendo seguro mientras no se descongele.

## Modelo: heladera y freezer

`ContenedorComida` es la base compartida: guarda comida, suma cantidades si el nombre ya existe, busca ignorando mayúsculas y espacios, quita y traslada. `Heladera` y `Freezer` solo definen su `medio` y con eso recalculan el vencimiento estimado al agregar.

Ambos ofrecen:

- `agregar_comida(comida)`
- `get_comidas()` (copia), `get_comida_por_nombre(nombre)`, `quitar_comida(nombre)`
- `mover_comida(nombre, destino)`: quita la comida de este contenedor y la guarda en el otro, recalculando la fecha estimada. Si el destino ya tiene esa comida, suma la cantidad; si el tipo choca, falla sin perderla.

Una comida pertenece a un solo contenedor: agregar el mismo objeto dos veces o a otro contenedor falla con `ComidaEnUsoError`. Para cambiarla de medio se usa `mover_comida()`. Al combinar, la comida entrante no se modifica: solo cambia la que ya estaba guardada.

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

`ListaDeTareas` ofrece:

- `agregar_tarea(tarea)`: dos tareas con el mismo nombre no se permiten (`TareaYaExisteError`).
- `get_tareas()`, `get_tarea_por_nombre(nombre)`, `tareas_pendientes()`.
- `get_tareas_por_responsable(persona)`: compara por nombre, porque `Persona` todavía no tiene identificador.
- `marcar_como_hecha(nombre)`: cambia el estado de la misma tarea.
- `quitar_tarea(nombre)`.

`tareas_pendientes()` devuelve **solo** las que están en estado `PENDIENTE` (no incluye `EN_CURSO`). La búsqueda por nombre ignora mayúsculas y espacios, igual que en los contenedores de comida.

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
lista.marcar_como_hecha("sacar la basura")
assert lista.tareas_pendientes() == []
```

## Cómo correrlo

Desde `backend/`:

```bash
uv sync
uv run pytest -q
uv run ruff check .
```

## Después

1. Calendario familiar, reutilizando tareas y comidas como eventos.
2. Puertos y repositorios para persistencia.
3. Adaptador HTTP y, por último, la página web / app.
