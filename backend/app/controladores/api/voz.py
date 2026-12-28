"""Ruta de interpretación de voz de la API."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.controladores.api.esquemas import VozEntrada
from app.controladores.api.presentacion import propuesta_a_respuesta
from app.domain.fechas import hoy as hoy_en_argentina
from app.voz.ia import AVISO_CUOTA, MOTIVO_CUOTA
from app.voz.ia import interpretar as interpretar_dictado
from app.voz.parser import interpretar as interpretar_comando

AYUDA_DE_VOZ = (
    "No pude interpretarlo. Probá «agregá dos yogures a la heladera» "
    "o «comprar detergente»."
)

router = APIRouter()


@router.post("/voz/interpretar")
def interpretar_voz(entrada: VozEntrada) -> dict[str, Any]:
    """Interpreta una frase y devuelve qué haría; no guarda nada."""
    hoy = entrada.hoy if entrada.hoy is not None else hoy_en_argentina()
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
        "propuestas": [propuesta_a_respuesta(propuesta) for propuesta in propuestas],
        "detalle": None if propuestas else AYUDA_DE_VOZ,
    }
