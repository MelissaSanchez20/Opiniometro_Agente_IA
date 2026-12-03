"""Cliente del modelo de lenguaje (Groq, API compatible con OpenAI)."""

import os

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

load_dotenv()

MODELO = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
URL_BASE = "https://api.groq.com/openai/v1"
TIMEOUT_SEG = 30.0


class ErrorModelo(Exception):
    """El modelo de lenguaje no pudo responder."""


def llamar_modelo(mensajes: list, herramientas: list | None = None):
    """Hace una llamada al modelo y devuelve el mensaje de respuesta.

    La temperatura es 0 para que las respuestas sean lo más repetibles posible.
    """
    clave = os.getenv("GROQ_API_KEY")
    if not clave:
        raise ErrorModelo("Falta GROQ_API_KEY en el archivo .env.")

    parametros = {"model": MODELO, "messages": mensajes, "temperature": 0}
    if herramientas:
        parametros["tools"] = herramientas
        parametros["tool_choice"] = "auto"

    try:
        cliente = OpenAI(api_key=clave, base_url=URL_BASE, timeout=TIMEOUT_SEG)
        respuesta = cliente.chat.completions.create(**parametros)
    except OpenAIError as error:
        raise ErrorModelo("No se pudo obtener respuesta del modelo de lenguaje.") from error

    return respuesta.choices[0].message