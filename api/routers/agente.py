"""Router del agente de IA: expone el asistente de reseñas en /api/v1/agente."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.agente.agente import responder

router = APIRouter(prefix="/agente", tags=["Agente de IA"])


class MensajeRequest(BaseModel):
    """Mensaje que el usuario le envía al asistente."""

    mensaje: str = Field(..., description="Mensaje del usuario para el asistente.")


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