"""Herramientas del agente: envuelven el servicio de predicción del primer parcial.

Cada herramienta valida sus argumentos, llama a la API real por HTTP y devuelve
siempre un diccionario con la clave "ok". Si algo falla, devuelve un mensaje
claro en lugar de lanzar una excepción.
"""

import os

import httpx

API_URL = os.getenv("OPINIOMETRO_API_URL", "http://127.0.0.1:8000")
PREFIJO = "/api/v1"
TIMEOUT_SEG = 10.0
MIN_CARACTERES = 3
MAX_CARACTERES = 5000


def clasificar_resena(texto: str) -> dict:
    """Clasifica una reseña como positiva o negativa con el modelo real."""
    if not isinstance(texto, str) or len(texto.strip()) < MIN_CARACTERES:
        return {"ok": False, "error": "La reseña está vacía o es demasiado corta."}
    if len(texto) > MAX_CARACTERES:
        return {"ok": False, "error": f"La reseña supera los {MAX_CARACTERES} caracteres."}

    try:
        respuesta = httpx.post(
            f"{API_URL}{PREFIJO}/predict",
            json={"texto": texto, "modelo": "auto"},
            timeout=TIMEOUT_SEG,
        )
        respuesta.raise_for_status()
        datos = respuesta.json()
        return {
            "ok": True,
            "sentimiento": datos["clase"],
            "probabilidad": datos["probabilidad"],
            "certeza_porcentaje": datos["confianza_porcentaje"],
            "modelo": datos["modelo_usado"],
        }
    except httpx.HTTPStatusError as error:
        codigo = error.response.status_code
        return {"ok": False, "error": f"El servicio de predicción respondió con error {codigo}."}
    except httpx.HTTPError:
        return {"ok": False, "error": "No se pudo conectar con el servicio de predicción."}
    except (ValueError, KeyError):
        return {"ok": False, "error": "El servicio de predicción devolvió una respuesta inesperada."}


def consultar_metricas() -> dict:
    """Consulta las métricas del modelo que está en producción."""
    try:
        respuesta = httpx.get(f"{API_URL}{PREFIJO}/metrics", timeout=TIMEOUT_SEG)
        respuesta.raise_for_status()
        datos = respuesta.json()
        activo = next(m for m in datos["modelos"] if m["es_activo"])
        metricas = activo["metricas"]
        return {
            "ok": True,
            "modelo": activo["nombre"],
            "accuracy": metricas["accuracy"],
            "f1_macro": metricas["f1_macro"],
            "precision": metricas["precision"],
            "recall": metricas["recall"],
        }
    except httpx.HTTPStatusError as error:
        codigo = error.response.status_code
        return {"ok": False, "error": f"El servicio de métricas respondió con error {codigo}."}
    except httpx.HTTPError:
        return {"ok": False, "error": "No se pudo conectar con el servicio de métricas."}
    except (ValueError, KeyError, StopIteration):
        return {"ok": False, "error": "El servicio de métricas devolvió una respuesta inesperada."}