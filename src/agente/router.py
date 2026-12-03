"""Router: el modelo de lenguaje identifica la intención de la solicitud."""

import json
import re

from src.agente.llm import llamar_modelo

RUTAS = ("analizar_resena", "consultar_metricas", "pedir_informacion", "fuera_de_alcance")

INSTRUCCIONES = """Eres el router de un asistente para dueños de restaurantes.
Lee el mensaje del usuario y elige UNA ruta:
- analizar_resena: el mensaje incluye el texto de una reseña de cliente para analizar.
- consultar_metricas: pregunta por la calidad, la precisión o las métricas del modelo del sistema.
- pedir_informacion: quiere analizar una reseña pero no incluyó el texto de la reseña.
- fuera_de_alcance: cualquier otro tema (recetas, política, programación, etc.).
Responde SOLO con un JSON así: {"ruta": "<ruta>", "motivo": "<explicación corta>"}"""


def elegir_ruta(mensaje: str, llm=llamar_modelo) -> dict:
    """Pide al modelo que elija una ruta y devuelve {"ruta": ..., "motivo": ...}."""
    respuesta = llm(
        [
            {"role": "system", "content": INSTRUCCIONES},
            {"role": "user", "content": mensaje},
        ]
    )
    return _interpretar(respuesta.content)


def _interpretar(texto: str | None) -> dict:
    """Extrae el JSON de la respuesta. Si no es válido, usa la ruta más segura."""
    coincidencia = re.search(r"\{.*\}", texto or "", re.DOTALL)
    if coincidencia:
        try:
            datos = json.loads(coincidencia.group(0))
        except json.JSONDecodeError:
            datos = {}
        if datos.get("ruta") in RUTAS:
            return {"ruta": datos["ruta"], "motivo": str(datos.get("motivo", ""))}
    return {
        "ruta": "fuera_de_alcance",
        "motivo": "No se pudo interpretar la decisión del modelo.",
    }