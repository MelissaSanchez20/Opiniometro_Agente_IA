"""Router del agente de IA: expone el asistente de reseñas en /api/v1/agente."""

from typing import Literal, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.agente import aprobacion
from src.agente.agente import responder

router = APIRouter(prefix="/agente", tags=["Agente de IA"])


class MensajeRequest(BaseModel):
    """Mensaje que el usuario le envía al asistente."""

    mensaje: str = Field(..., description="Mensaje del usuario para el asistente.")


class DecisionRequest(BaseModel):
    """Decisión de la persona sobre una respuesta sugerida que quedó pendiente."""

    solicitud_id: str = Field(
        ..., description="Identificador de la solicitud con respuesta pendiente."
    )
    decision: Literal["aprobar", "editar", "rechazar"] = Field(
        ..., description="Qué hacer con la respuesta sugerida."
    )
    texto_editado: Optional[str] = Field(
        default=None, description="Texto corregido. Obligatorio si la decisión es editar."
    )


@router.post(
    "/mensaje",
    summary="Enviar un mensaje al asistente de reseñas",
    description=(
        "El agente decide qué hacer: analizar una reseña con el modelo del sistema, "
        "consultar las métricas, pedir información que falta o rechazar un tema fuera de alcance."
    ),
)
def enviar_mensaje(solicitud: MensajeRequest) -> dict:
    """Atiende el mensaje con el agente.

    Es `def` y no `async def` a propósito: así FastAPI lo ejecuta en otro hilo y el
    servidor sigue libre para atender la llamada que el agente hace a /predict.
    """
    return responder(solicitud.mensaje)


@router.post(
    "/decision",
    summary="Aprobar, editar o rechazar la respuesta sugerida",
    description=(
        "Human in the loop: el agente no guarda la respuesta sugerida hasta que una "
        "persona la apruebe o la edite. Si se rechaza, no se guarda nada."
    ),
)
def decidir(solicitud: DecisionRequest) -> dict:
    """Aplica la decisión de la persona sobre la respuesta pendiente."""
    return aprobacion.decidir(solicitud.solicitud_id, solicitud.decision, solicitud.texto_editado)