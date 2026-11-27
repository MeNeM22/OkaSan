# OkaSan

Aplicación de gestión del hogar: inventario de heladeras, tareas del hogar y calendario familiar. Se construye por partes, empezando por el dominio.

## Estado actual

Fase 1: **solo dominio**. No hay API, base de datos ni interfaz. Todo vive en objetos Python y se prueba con pytest.

```
backend/
  app/
    domain/
      errores.py       # errores compartidos del dominio
      nombres.py       # normalizar_nombre(), regla compartida de búsqueda
      heladera/        # contexto de comida y conservación
        comida.py
        tipo_comida.py
        conservacion.py  # días estimados y fuentes
        carne.py
        pescado.py
        fruta.py
        verdura.py
        heladera.py
      tareas/          # contexto de tareas del hogar
        persona.py
        tarea.py
        lista_tareas.py
  tests/
    test_comida.py
    test_subclases.py
    test_heladera.py
    test_persona.py
    test_tarea.py
    test_lista_tareas.py
```

El dominio no importa frameworks ni persistencia. Cuando se agregue una interfaz, los errores de dominio se traducirán afuera (en un adaptador HTTP, por ejemplo).

## Modelo: heladera

`Comida` es mutable y tiene:

- `get_nombre()`, `get_fecha_vencimiento()`, `get_cantidad()`, `get_tipo()`
- `get_fecha_es_estimada()`: indica si el vencimiento lo calculó el sistema o lo puso el usuario.
- `get_dias_conservacion_recomendados()`
- `aumentar_cantidad(cantidad)`: suma unidades **sobre la misma comida**.
- `esta_vencida(fecha_actual=None)`
- `combinar_con(otra_comida)`: suma cantidades, conserva la fecha más próxima y exige mismo nombre y tipo (`ComidasDistintasError` si no).

La fecha de vencimiento es **opcional**: si no se pasa, se estima con el día conservador de cada tipo (`date.today() + días`) y se marca como estimada. `Comida` genérica (`TipoComida.OTRO`) no tiene estimación y se guarda sin fecha.

Las clases hijas fijan su `tipo` automáticamente y no hace falta pasarlo:

| Clase | Dato propio | Días estimados en heladera |
| --- | --- | --- |
| `Carne` | — | 3 (cortes frescos, sin congelar) |
| `Pescado` | `get_origen()` | 1 (pescado fresco) |
| `Fruta` | `get_temporada()` | 7 |
| `Verdura` | `get_temporada()` | 5 |

Los días y sus fuentes (USDA FSIS, FoodSafety.gov y FoodKeeper) están documentados en `backend/app/domain/heladera/conservacion.py`. Son orientativos: no reemplazan el control visual del alimento. `Carne` no tiene `corte`: el nombre ya identifica el producto. El `Freezer` se agregará más adelante para separar conservación refrigerada de congelada.

`Heladera` guarda comidas (incluidas las subclases) y ofrece:

- `agregar_comida(comida)`: si el nombre ya existe, **suma la cantidad** en vez de duplicar.
- `get_comidas()`: devuelve una copia de la lista.
- `get_comida_por_nombre(nombre)`: búsqueda ignorando mayúsculas y espacios.
- `quitar_comida(nombre)`: devuelve la comida quitada o falla con `ComidaNoEncontradaError`.

Ejemplo:

```python
from datetime import date

from app.domain.heladera import Fruta, Heladera

heladera = Heladera()
heladera.agregar_comida(
    Fruta.crear(nombre="Manzanas", fecha_vencimiento=date(2026, 12, 10), cantidad=3)
)
heladera.agregar_comida(
    Fruta.crear(nombre="Manzanas", fecha_vencimiento=date(2026, 12, 15), cantidad=1)
)

assert heladera.get_comidas()[0].get_cantidad() == 4
assert heladera.get_comidas()[0].get_fecha_vencimiento() == date(2026, 12, 10)
```

## Modelo: tareas

`Persona` es alguien del hogar con `get_nombre()` validado. Todavía no es un usuario con login.

`Tarea` es mutable y tiene:

- `get_nombre()`, `get_estado()`, `get_responsable()`, `get_fecha_limite()`
- `cambiar_estado(estado)`: `EstadoTarea` es `PENDIENTE`, `EN_CURSO` o `HECHA` (por defecto `PENDIENTE`).
- `asignar_responsable(persona)` y `quitar_responsable()`.

`ListaDeTareas` ofrece:

- `agregar_tarea(tarea)`: dos tareas con el mismo nombre no se permiten (`TareaYaExisteError`).
- `get_tareas()`, `get_tarea_por_nombre(nombre)`, `tareas_pendientes()`.
- `get_tareas_por_responsable(persona)`: compara por nombre, porque `Persona` todavía no tiene identificador.
- `marcar_como_hecha(nombre)`: cambia el estado de la misma tarea.
- `quitar_tarea(nombre)`.

`tareas_pendientes()` devuelve **solo** las que están en estado `PENDIENTE` (no incluye `EN_CURSO`). La búsqueda por nombre ignora mayúsculas y espacios, igual que en la heladera.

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
2. Clase `Freezer` para distinguir conservación refrigerada de congelada.
3. Puertos y repositorios para persistencia.
4. Adaptador HTTP y, por último, la página web / app.
