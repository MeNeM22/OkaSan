# OkaSan

Aplicación de gestión del hogar: inventario de heladeras, tareas del hogar y calendario familiar. Se construye por partes, empezando por el dominio.

## Estado actual

Fase 1: **solo dominio**. No hay API, base de datos ni interfaz. Todo vive en objetos Python y se prueba con pytest.

```
backend/
  app/
    domain/
      errores.py    # errores del dominio
      comida.py     # Comida (clase padre) y TipoComida
      carne.py      # Carne (fija TipoComida.CARNE)
      pescado.py    # Pescado (fija TipoComida.PESCADO)
      fruta.py      # Fruta (fija TipoComida.FRUTA)
      verdura.py    # Verdura (fija TipoComida.VERDURA)
      heladera.py   # Heladera, contenedor de comida
      persona.py    # Persona, responsable de tareas
      tarea.py      # Tarea y EstadoTarea
      lista_tareas.py  # ListaDeTareas, contenedor de tareas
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

- `get_nombre()`
- `get_fecha_vencimiento()`
- `get_cantidad()`
- `get_tipo()` (`TipoComida`: `FRUTA`, `VERDURA`, `CARNE`, `PESCADO`, `PASTA`, `LACTEO`, `OTRO`)
- `aumentar_cantidad(cantidad)`: suma unidades **sobre la misma comida**.
- `esta_vencida(fecha_actual=None)`
- `combinar_con(otra_comida)`: usa `aumentar_cantidad()` y conserva la fecha de vencimiento más próxima.

Las clases hijas (`Carne`, `Pescado`, `Fruta`, `Verdura`) fijan su `tipo` automáticamente, por lo que no hace falta pasarlo al crearlas. Agregán sus propios datos y una recomendación orientativa de conservación en heladera:

| Clase | Dato propio | `get_dias_conservacion_recomendados()` |
| --- | --- | --- |
| `Carne` | `get_corte()` | 3 (sin congelar) |
| `Pescado` | `get_origen()` | 2 (sin congelar) |
| `Fruta` | `get_temporada()` | 7 |
| `Verdura` | `get_temporada()` | 5 |

Ejemplo: al elegir "Carne" en la futura página se crea `Carne.crear(nombre="Bife de chorizo", ...)`, sin pasar `tipo="carne"` a mano. El `Freezer` se agregará más adelante para separar conservación refrigerada de congelada.

`Heladera` guarda comidas (incluidas las subclases) y ofrece:

- `agregar_comida(comida)`: si el nombre ya existe, **suma la cantidad** en vez de duplicar.
- `get_comidas()`: devuelve una copia de la lista.
- `get_comida_por_nombre(nombre)`: búsqueda ignorando mayúsculas y espacios.
- `quitar_comida(nombre)`: devuelve la comida quitada o falla con `ComidaNoEncontradaError`.

Ejemplo:

```python
from datetime import date

from app.domain.comida import Comida
from app.domain.heladera import Heladera

heladera = Heladera()
heladera.agregar_comida(
    Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 10),
        cantidad=3,
        tipo="fruta",
    )
)
heladera.agregar_comida(
    Comida.crear(
        nombre="Manzanas",
        fecha_vencimiento=date(2026, 12, 15),
        cantidad=1,
        tipo="fruta",
    )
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
- `get_tareas_por_responsable(persona)`.
- `marcar_como_hecha(nombre)`: cambia el estado de la misma tarea.
- `quitar_tarea(nombre)`.

La búsqueda por nombre ignora mayúsculas y espacios, igual que en la heladera.

Ejemplo:

```python
from datetime import date

from app.domain.lista_tareas import ListaDeTareas
from app.domain.persona import Persona
from app.domain.tarea import Tarea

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
