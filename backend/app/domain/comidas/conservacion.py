"""Plazos orientativos de conservación y sus fuentes.

Los valores son el extremo conservador de los rangos publicados. Se usan solo
cuando no se informa una fecha de vencimiento. No reemplazan el control visual
del alimento.

En heladera (4 °C o menos) los plazos son de seguridad. En freezer (-18 °C o
menos) son de **calidad**: el alimento sigue siendo seguro indefinidamente
mientras se mantenga congelado, pero pierde textura y sabor con el tiempo.

Fuentes:
- USDA FSIS, Cold Storage Chart:
  https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/steps-keep-food-safe
- FoodSafety.gov, Cold Food Storage Chart:
  https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts
- FoodKeeper (USDA / Cornell / Food Marketing Institute) y NCHFP:
  https://nchfp.uga.edu/how/general/how-long-can-i-store-frozen-foods/
"""

from __future__ import annotations

from calendar import monthrange
from datetime import date, timedelta
from enum import StrEnum

from app.domain.comidas.tipo_comida import TipoComida
from app.domain.fechas import fecha_o_hoy


class MedioConservacion(StrEnum):
    """Dónde se guarda la comida: refrigerada o congelada."""

    REFRIGERADA = "refrigerada"
    CONGELADA = "congelada"


MESES_POR_ANIO = 12
PRIMER_MES = 1


DIAS_REFRIGERADOS: dict[TipoComida, int] = {
    TipoComida.CARNE: 3,  # USDA: cortes frescos 3-5 días (extremo bajo)
    TipoComida.PESCADO: 1,  # USDA: pescado fresco 1-2 días (extremo bajo)
    TipoComida.FRUTA: 7,  # FoodKeeper: de 3 días (plátano) a 4-6 semanas (manzana)
    TipoComida.VERDURA: 5,  # FoodKeeper: hojas verdes 3-7 días, brócoli 3-5 días
}

MESES_CONGELADOS: dict[TipoComida, int] = {
    TipoComida.CARNE: 4,  # USDA/FoodSafety.gov: cortes frescos 4-12 meses
    TipoComida.PESCADO: 3,  # USDA FSIS: pescado 3-8 meses; peces grasos 2-3
    TipoComida.FRUTA: 8,  # NCHFP/FoodKeeper: frutas 8-12 meses
    TipoComida.VERDURA: 8,  # NCHFP/FoodKeeper: verduras 8-12 meses
}

TABLA_PLAZOS_POR_MEDIO: dict[MedioConservacion, dict[TipoComida, int]] = {
    MedioConservacion.REFRIGERADA: DIAS_REFRIGERADOS,
    MedioConservacion.CONGELADA: MESES_CONGELADOS,
}


def plazo_recomendado(tipo: TipoComida, medio: MedioConservacion) -> int | None:
    """Días o meses estimados según el medio, o None si no hay estimación."""
    return TABLA_PLAZOS_POR_MEDIO[MedioConservacion(medio)].get(tipo)


def _sumar_meses(fecha: date, meses: int) -> date:
    """Suma meses manteniendo el día válido (por ejemplo, 31 enero + 1 mes = 28 febrero)."""
    indice_mes = fecha.month - PRIMER_MES + meses
    anio = fecha.year + indice_mes // MESES_POR_ANIO
    mes = indice_mes % MESES_POR_ANIO + PRIMER_MES
    dia = min(fecha.day, monthrange(anio, mes)[1])
    return date(anio, mes, dia)


def estimar_vencimiento(
    tipo: TipoComida,
    medio: MedioConservacion,
    fecha_desde: date | None = None,
) -> date | None:
    """Calcula la fecha estimada para ese tipo y medio desde la fecha dada."""
    plazo = plazo_recomendado(tipo, medio)
    if plazo is None:
        return None

    inicio = fecha_o_hoy(fecha_desde)
    if MedioConservacion(medio) is MedioConservacion.CONGELADA:
        return _sumar_meses(inicio, plazo)
    return inicio + timedelta(days=plazo)
