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
      heladera.py   # Heladera, contenedor de comida
  tests/
    test_comida.py
    test_heladera.py
```

El dominio no importa frameworks ni persistencia. Cuando se agregue una interfaz, los errores de dominio se traducirán afuera (en un adaptador HTTP, por ejemplo).

## Modelo

`Comida` es inmutable y tiene:

- `get_nombre()`
- `get_fecha_vencimiento()`
- `get_cantidad()`
- `get_tipo()` (`TipoComida`: `FRUTA`, `VERDURA`, `CARNE`, `PESCADO`, `PASTA`, `LACTEO`, `OTRO`)
- `esta_vencida(fecha_actual=None)`
- `combinar_con(otra_comida)`: suma cantidades y conserva la fecha de vencimiento más próxima.

`Heladera` guarda comidas y ofrece:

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

## Cómo correrlo

Desde `backend/`:

```bash
uv sync
uv run pytest -q
uv run ruff check .
```

## Después

1. Clases hijas (`Carne`, `Pescado`, `Fruta`, `Verdura`, ...) cuando tengan datos propios.
2. Puertos y repositorios para persistencia.
3. Adaptador HTTP y, por último, la página web / app.
