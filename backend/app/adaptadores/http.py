"""Adaptador HTTP: expone el servicio de aplicación con FastAPI.

Traduce JSON a objetos del dominio y errores de dominio a códigos HTTP. No
contiene reglas de negocio: eso sigue estando en `app/domain`.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.adaptadores.fabricas_comida import fabricar_comida
from app.domain.comidas import Comida, TipoComida, Unidad
from app.domain.comidas.conservacion import MedioConservacion
from app.domain.errores import (
    ComidaEnUsoError,
    ComidaNoEncontradaError,
    ComidasDistintasError,
    DominioError,
    TareaNoEncontradaError,
    TareaYaExisteError,
)
from app.domain.puertos import RepositorioEstado
from app.domain.tareas import EstadoTarea, Persona, Tarea
from app.infraestructura.errores import ErrorDeDatosGuardados
from app.infraestructura.mapper import (
    comida_a_datos,
    estado_a_datos_por_medio,
    tarea_a_datos,
)
from app.resolucion_hogar import (
    CookieDelHogar,
    resolver_hogar,
    servicio_del_hogar,
)
from app.servicio_hogar import ServicioHogar
from app.voz.ia import AVISO_CUOTA, MOTIVO_CUOTA
from app.voz.ia import interpretar as interpretar_dictado
from app.voz.modelos import LONGITUD_MAXIMA_DE_FRASE, Propuesta
from app.voz.parser import interpretar as interpretar_comando
from app.web.controladores import registrar_web

AYUDA_DE_VOZ = (
    "No pude interpretarlo. Probá «agregá dos yogures a la heladera» "
    "o «comprar detergente»."
)

NO_ENCONTRADOS = (ComidaNoEncontradaError, TareaNoEncontradaError)
CONFLICTOS = (ComidaEnUsoError, ComidasDistintasError, TareaYaExisteError)

class ComidaEntrada(BaseModel):
    """Datos que llegan por HTTP para crear una comida."""

    nombre: str
    cantidad: int = Field(gt=0)
    unidad: Unidad = Unidad.UNIDADES
    medio: MedioConservacion
    aparato: str | None = None
    fecha_vencimiento: date | None = None
    tipo: TipoComida = TipoComida.OTRO
    origen: str | None = None
    temporada: str | None = None


class MovimientoEntrada(BaseModel):
    """Datos para mover una comida de un contenedor a otro."""

    nombre: str
    desde: MedioConservacion
    hacia: MedioConservacion
    aparato: str | None = None


class TareaEntrada(BaseModel):
    """Datos que llegan por HTTP para crear una tarea."""

    nombre: str
    responsable: str | None = None
    fecha_limite: date | None = None
    estado: EstadoTarea = EstadoTarea.PENDIENTE


class EstadoEntrada(BaseModel):
    """Nuevo estado de una tarea."""

    estado: EstadoTarea


class ResponsableEntrada(BaseModel):
    """Nombre de la persona a asignar."""

    nombre: str


class VozEntrada(BaseModel):
    """Frase dictada o escrita que se quiere interpretar."""

    texto: str = Field(min_length=1, max_length=LONGITUD_MAXIMA_DE_FRASE)
    hoy: date | None = None


def _crear_comida(entrada: ComidaEntrada) -> Comida:
    return fabricar_comida(
        entrada.tipo,
        nombre=entrada.nombre,
        cantidad=entrada.cantidad,
        unidad=entrada.unidad,
        fecha_vencimiento=entrada.fecha_vencimiento,
        origen=entrada.origen,
        temporada=entrada.temporada,
    )


def _crear_tarea(entrada: TareaEntrada) -> Tarea:
    responsable = (
        Persona.crear(nombre=entrada.responsable)
        if entrada.responsable is not None
        else None
    )
    return Tarea.crear(
        nombre=entrada.nombre,
        estado=entrada.estado,
        responsable=responsable,
        fecha_limite=entrada.fecha_limite,
    )


def _con_dias_para_vencer(datos: dict[str, Any], objeto: Comida | Tarea) -> dict[str, Any]:
    """Agrega a los datos los días que faltan para vencer."""
    return {**datos, "dias_para_vencer": objeto.dias_para_vencer()}


def _datos_comida_api(comida: Comida) -> dict[str, Any]:
    """Serializa una comida para la API, con los días que faltan para vencer."""
    return _con_dias_para_vencer(comida_a_datos(comida), comida)


def _datos_tarea_api(tarea: Tarea) -> dict[str, Any]:
    """Serializa una tarea para la API, con los días que faltan para vencer."""
    return _con_dias_para_vencer(tarea_a_datos(tarea), tarea)


def _tareas_api(tareas: list[Tarea]) -> list[dict[str, Any]]:
    """Serializa una lista de tareas para la API."""
    return [_datos_tarea_api(tarea) for tarea in tareas]


def _datos_propuesta(propuesta: Propuesta) -> dict[str, Any]:
    """Serializa una propuesta de voz, todavía sin ejecutar."""
    return {
        "accion": propuesta.accion.value,
        "nombre": propuesta.nombre,
        "cantidad": propuesta.cantidad,
        "medio": propuesta.medio.value if propuesta.medio is not None else None,
        "tipo": propuesta.tipo.value if propuesta.tipo is not None else None,
        "fecha_limite": (
            propuesta.fecha_limite.isoformat() if propuesta.fecha_limite else None
        ),
        "responsable": propuesta.responsable,
        "desde": propuesta.desde.value if propuesta.desde is not None else None,
        "hacia": propuesta.hacia.value if propuesta.hacia is not None else None,
        "avisos": list(propuesta.avisos),
    }


def _codigo_de_error(error: DominioError) -> int:
    if isinstance(error, NO_ENCONTRADOS):
        return 404
    if isinstance(error, CONFLICTOS):
        return 409
    return 400


def crear_app(servicio: ServicioHogar) -> FastAPI:
    """Crea la aplicación con un hogar fijo. La usan los tests de las capas."""
    return _crear_app(servicio_fijo=servicio, repositorio=None)


def crear_app_con_hogares(repositorio: RepositorioEstado) -> FastAPI:
    """Crea la aplicación que elige el hogar por link o cookie en cada request."""
    return _crear_app(servicio_fijo=None, repositorio=repositorio)


def _crear_app(
    *,
    servicio_fijo: ServicioHogar | None,
    repositorio: RepositorioEstado | None,
) -> FastAPI:
    app = FastAPI(
        title="OkaSan", version="1", dependencies=[Depends(resolver_hogar)]
    )
    app.state.servicio_fijo = servicio_fijo
    app.state.repositorio = repositorio
    app.add_middleware(CookieDelHogar)

    @app.exception_handler(DominioError)
    async def error_de_dominio(_request: Request, exc: DominioError) -> JSONResponse:
        return JSONResponse(
            status_code=_codigo_de_error(exc),
            content={"detalle": str(exc)},
        )

    @app.exception_handler(ErrorDeDatosGuardados)
    async def error_de_guardado(_request: Request, exc: ErrorDeDatosGuardados) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detalle": str(exc)})

    @app.get("/health")
    def health() -> dict[str, str]:
        """Chequeo simple: si responde, la aplicación está levantada."""
        return {"status": "ok"}

    @app.get("/estado")
    def get_estado(request: Request) -> dict[str, Any]:
        return estado_a_datos_por_medio(servicio_del_hogar(request).get_estado())

    @app.post("/voz/interpretar")
    def interpretar_voz(entrada: VozEntrada) -> dict[str, Any]:
        """Interpreta una frase y devuelve qué haría; no guarda nada."""
        hoy = entrada.hoy if entrada.hoy is not None else date.today()
        propuestas, motivo = interpretar_dictado(entrada.texto, hoy=hoy)
        motor = "ia"
        aviso = None
        if propuestas is None:
            # Sin clave, sin internet o con una respuesta rara: siguen las reglas.
            propuestas = interpretar_comando(entrada.texto, hoy=hoy)
            motor = "reglas"
            # Con el cupo gratis agotado, las reglas entienden menos: se avisa.
            if motivo == MOTIVO_CUOTA:
                aviso = AVISO_CUOTA
        return {
            "texto": entrada.texto,
            "hoy": hoy.isoformat(),
            "motor": motor,
            "aviso": aviso,
            "propuestas": [_datos_propuesta(propuesta) for propuesta in propuestas],
            "detalle": None if propuestas else AYUDA_DE_VOZ,
        }

    @app.get("/comidas")
    def listar_comidas(
        request: Request, medio: MedioConservacion, aparato: str | None = None
    ) -> list[dict[str, Any]]:
        comidas = servicio_del_hogar(request).get_comidas_ordenadas_por_vencimiento(
            medio, aparato_id=aparato
        )
        return [_datos_comida_api(comida) for comida in comidas]

    @app.post("/comidas", status_code=201)
    def agregar_comida(request: Request, entrada: ComidaEntrada) -> dict[str, Any]:
        comida = _crear_comida(entrada)
        servicio_del_hogar(request).agregar_comida(
            comida, medio=entrada.medio, aparato_id=entrada.aparato
        )
        return _datos_comida_api(comida)

    @app.post("/comidas/mover")
    def mover_comida(request: Request, entrada: MovimientoEntrada) -> dict[str, Any]:
        movida = servicio_del_hogar(request).mover_comida(
            entrada.nombre,
            desde=entrada.desde,
            hacia=entrada.hacia,
            aparato_id=entrada.aparato,
        )
        return _datos_comida_api(movida)

    @app.delete("/comidas/{nombre}")
    def quitar_comida(
        request: Request,
        nombre: str,
        medio: MedioConservacion,
        aparato: str | None = None,
    ) -> dict[str, Any]:
        return _datos_comida_api(
            servicio_del_hogar(request).quitar_comida(
                nombre, medio=medio, aparato_id=aparato
            )
        )

    @app.get("/tareas")
    def listar_tareas(request: Request) -> list[dict[str, Any]]:
        return _tareas_api(servicio_del_hogar(request).get_tareas_ordenadas_por_vencimiento())

    @app.get("/tareas/pendientes")
    def tareas_pendientes(request: Request) -> list[dict[str, Any]]:
        return _tareas_api(servicio_del_hogar(request).get_tareas_pendientes())

    @app.get("/tareas/vencidas")
    def tareas_vencidas(
        request: Request,
        fecha_actual: date | None = None,
    ) -> list[dict[str, Any]]:
        return _tareas_api(servicio_del_hogar(request).get_tareas_vencidas(fecha_actual))

    @app.get("/tareas/proximas")
    def tareas_proximas(
        request: Request,
        fecha_actual: date | None = None,
    ) -> list[dict[str, Any]]:
        return _tareas_api(servicio_del_hogar(request).get_tareas_proximas(fecha_actual))

    @app.post("/tareas", status_code=201)
    def agregar_tarea(request: Request, entrada: TareaEntrada) -> dict[str, Any]:
        tarea = _crear_tarea(entrada)
        servicio_del_hogar(request).agregar_tarea(tarea)
        return _datos_tarea_api(tarea)

    @app.patch("/tareas/{nombre}/estado")
    def cambiar_estado(
        request: Request,
        nombre: str,
        entrada: EstadoEntrada,
    ) -> dict[str, Any]:
        tarea = servicio_del_hogar(request).cambiar_estado_tarea(nombre, entrada.estado)
        return _datos_tarea_api(tarea)

    @app.put("/tareas/{nombre}/responsable")
    def asignar_responsable(
        request: Request,
        nombre: str,
        entrada: ResponsableEntrada,
    ) -> dict[str, Any]:
        persona = Persona.crear(nombre=entrada.nombre)
        return _datos_tarea_api(servicio_del_hogar(request).asignar_responsable(nombre, persona))

    @app.delete("/tareas/{nombre}/responsable")
    def quitar_responsable(request: Request, nombre: str) -> dict[str, Any]:
        return _datos_tarea_api(servicio_del_hogar(request).quitar_responsable(nombre))

    @app.delete("/tareas/{nombre}")
    def quitar_tarea(request: Request, nombre: str) -> dict[str, Any]:
        return _datos_tarea_api(servicio_del_hogar(request).quitar_tarea(nombre))

    registrar_web(app)
    return app
