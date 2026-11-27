"""Estimaciones de conservación en heladera (4 °C o menos) y sus fuentes.

Los valores son el extremo conservador de los rangos publicados. Se usan solo
cuando no se informa una fecha de vencimiento. No reemplazan el control visual
del alimento.

Fuentes:
- USDA FSIS, Cold Storage Chart:
  https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/steps-keep-food-safe
- FoodSafety.gov, Cold Food Storage Chart:
  https://www.foodsafety.gov/food-safety-charts/cold-food-storage-charts
- FoodKeeper (USDA / Cornell / Food Marketing Institute):
  https://ifdaonline.org/wp-content/uploads/2024/02/food-keeper-2015-pdf.pdf
"""

from app.domain.heladera.tipo_comida import TipoComida

DIAS_CONSERVACION_EN_HELADERA: dict[TipoComida, int] = {
    TipoComida.CARNE: 3,  # USDA: cortes frescos 3-5 días (extremo bajo)
    TipoComida.PESCADO: 1,  # USDA: pescado fresco 1-2 días (extremo bajo)
    TipoComida.FRUTA: 7,  # FoodKeeper: de 3 días (plátano) a 4-6 semanas (manzana)
    TipoComida.VERDURA: 5,  # FoodKeeper: hojas verdes 3-7 días, brócoli 3-5 días
}


def dias_conservacion_recomendados(tipo: TipoComida) -> int | None:
    """Días estimados en heladera, o None si no hay estimación para ese tipo."""
    return DIAS_CONSERVACION_EN_HELADERA.get(tipo)
