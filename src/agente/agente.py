"""Agente de reseñas.

Combina dos patrones de diseño agéntico:
- Router y especialistas: un primer paso del modelo elige la ruta.
- Tool use: el especialista pide herramientas con argumentos definidos
  y usa sus resultados reales (el modelo del primer parcial).
"""

import json

from src.agente import aprobacion, herramientas, registro
from src.agente.llm import ErrorModelo, llamar_modelo
from src.agente.router import elegir_ruta

MAX_CARACTERES_MENSAJE = 2000
MAX_LLAMADAS_HERRAMIENTAS = 2

MENSAJE_PEDIR_RESENA = (
    "Para analizar una reseña necesito el texto. "
    "Pégalo en tu mensaje, por ejemplo: «Analiza esta reseña: ...»."
)
MENSAJE_FUERA_DE_ALCANCE = (
    "Solo puedo analizar reseñas de restaurantes y consultar las métricas del modelo. "
    "¿Quieres que analice una reseña?"
)
MENSAJE_ERROR_MODELO = "El asistente no está disponible en este momento. Intenta de nuevo más tarde."

FUNCIONES = {
    "clasificar_resena": herramientas.clasificar_resena,
    "consultar_metricas": herramientas.consultar_metricas,
}

DEFINICIONES = {
    "clasificar_resena": {
        "type": "function",
        "function": {
            "name": "clasificar_resena",
            "description": (
                "Clasifica una reseña de restaurante en español como positiva o negativa "
                "con el modelo del sistema."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "texto": {
                        "type": "string",
                        "description": "Texto de la reseña del cliente, sin las instrucciones del usuario.",
                    }
                },
                "required": ["texto"],
            },
        },
    },
    "consultar_metricas": {
        "type": "function",
        "function": {
            "name": "consultar_metricas",
            "description": "Consulta las métricas del modelo que está en producción.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
}

INSTRUCCIONES_ANALISIS = """Eres un asistente para dueños de restaurantes.
1. Usa la herramienta clasificar_resena con el texto de la reseña del cliente.
2. Escribe una respuesta breve y amable (máximo 3 frases) dirigida al cliente.
3. Lee la reseña completa: si menciona alguna queja, reconócela y ofrece mejorar, aunque la
   clasificación sea positiva. Si el cliente dice que no volverá, no le digas que esperas verlo pronto.
Si la reseña es solo positiva, agradece. No inventes datos que no estén en la reseña.
Responde solo con el texto de la respuesta al cliente."""

INSTRUCCIONES_METRICAS = """Eres un asistente para dueños de restaurantes.
Usa la herramienta consultar_metricas y explica en 2 o 3 frases, con palabras simples,
qué tan bueno es el modelo. Usa solo los números que devuelva la herramienta."""


def responder(mensaje: str, llm=llamar_modelo, funciones=FUNCIONES) -> dict:
    """Atiende un mensaje del usuario y devuelve un diccionario con el resultado."""
    solicitud_id = registro.nueva_solicitud()
    registro.registrar(solicitud_id, "solicitud", mensaje=mensaje)

    if not isinstance(mensaje, str) or not mensaje.strip():
        return _cerrar(solicitud_id, "entrada_invalida", "Escribe un mensaje para empezar.")
    if len(mensaje) > MAX_CARACTERES_MENSAJE:
        return _cerrar(
            solicitud_id,
            "entrada_invalida",
            f"El mensaje supera los {MAX_CARACTERES_MENSAJE} caracteres.",
        )

    try:
        decision = elegir_ruta(mensaje, llm=llm)
        ruta = decision["ruta"]
        registro.registrar(solicitud_id, "ruta", **decision)

        if ruta == "pedir_informacion":
            return _cerrar(solicitud_id, "necesita_informacion", MENSAJE_PEDIR_RESENA, ruta=ruta)
        if ruta == "fuera_de_alcance":
            return _cerrar(solicitud_id, "fuera_de_alcance", MENSAJE_FUERA_DE_ALCANCE, ruta=ruta)
        if ruta == "consultar_metricas":
            return _especialista_metricas(solicitud_id, mensaje, llm, funciones)
        return _especialista_analisis(solicitud_id, mensaje, llm, funciones)
    except ErrorModelo as error:
        registro.registrar(solicitud_id, "error", detalle=str(error))
        return _cerrar(solicitud_id, "error", MENSAJE_ERROR_MODELO)


def _especialista_analisis(solicitud_id, mensaje, llm, funciones) -> dict:
    """Clasifica la reseña con la herramienta y redacta una respuesta sugerida."""
    mensajes = [
        {"role": "system", "content": INSTRUCCIONES_ANALISIS},
        {"role": "user", "content": mensaje},
    ]
    texto, resultados = _usar_herramientas(
        solicitud_id, mensajes, ["clasificar_resena"], llm, funciones
    )
    ruta = "analizar_resena"

    if resultados and not resultados[-1][1]["ok"]:
        return _cerrar(solicitud_id, "error_servicio", resultados[-1][1]["error"], ruta=ruta)

    clasificacion = next((r for nombre, r in resultados if nombre == "clasificar_resena"), None)
    if clasificacion is None or not texto:
        return _cerrar(
            solicitud_id, "error", "No pude completar el análisis. Intenta de nuevo.", ruta=ruta
        )

    respuesta_sugerida = texto.strip()
    aprobacion.registrar_pendiente(solicitud_id, clasificacion, respuesta_sugerida)
    return _cerrar(
        solicitud_id,
        "pendiente_aprobacion",
        "Revisa la respuesta sugerida antes de usarla.",
        ruta=ruta,
        clasificacion=clasificacion,
        respuesta_sugerida=respuesta_sugerida,
    )


def _especialista_metricas(solicitud_id, mensaje, llm, funciones) -> dict:
    """Consulta las métricas con la herramienta y las explica en palabras simples."""
    mensajes = [
        {"role": "system", "content": INSTRUCCIONES_METRICAS},
        {"role": "user", "content": mensaje},
    ]
    texto, resultados = _usar_herramientas(
        solicitud_id, mensajes, ["consultar_metricas"], llm, funciones
    )
    ruta = "consultar_metricas"

    if resultados and not resultados[-1][1]["ok"]:
        return _cerrar(solicitud_id, "error_servicio", resultados[-1][1]["error"], ruta=ruta)
    if not resultados or not texto:
        return _cerrar(
            solicitud_id, "error", "No pude consultar las métricas. Intenta de nuevo.", ruta=ruta
        )

    return _cerrar(
        solicitud_id, "completado", texto.strip(), ruta=ruta, metricas=resultados[-1][1]
    )


def _usar_herramientas(solicitud_id, mensajes, permitidas, llm, funciones):
    """Ciclo de Tool use. Devuelve (texto_final, lista de (nombre, resultado))."""
    resultados = []
    definiciones = [DEFINICIONES[nombre] for nombre in permitidas]

    for _ in range(MAX_LLAMADAS_HERRAMIENTAS + 1):
        respuesta = llm(mensajes, herramientas=definiciones)
        llamadas = respuesta.tool_calls or []
        if not llamadas:
            return respuesta.content, resultados
        if len(resultados) + len(llamadas) > MAX_LLAMADAS_HERRAMIENTAS:
            registro.registrar(solicitud_id, "error", detalle="Se superó el máximo de herramientas.")
            return None, resultados

        mensajes.append(_mensaje_asistente(respuesta, llamadas))
        for llamada in llamadas:
            nombre = llamada.function.name
            if nombre not in permitidas:
                argumentos = {}
                resultado = {"ok": False, "error": f"Herramienta no permitida: {nombre}."}
            else:
                argumentos = _leer_argumentos(llamada.function.arguments)
                resultado = _ejecutar(funciones[nombre], argumentos)
            registro.registrar(
                solicitud_id, "herramienta", nombre=nombre, argumentos=argumentos, resultado=resultado
            )
            resultados.append((nombre, resultado))
            mensajes.append(
                {
                    "role": "tool",
                    "tool_call_id": llamada.id,
                    "content": json.dumps(resultado, ensure_ascii=False),
                }
            )
        if not resultados[-1][1]["ok"]:
            return None, resultados

    return None, resultados


def _mensaje_asistente(respuesta, llamadas) -> dict:
    """Convierte la respuesta del modelo en el mensaje que se reenvía en el historial."""
    return {
        "role": "assistant",
        "content": respuesta.content or "",
        "tool_calls": [
            {
                "id": llamada.id,
                "type": "function",
                "function": {
                    "name": llamada.function.name,
                    "arguments": llamada.function.arguments,
                },
            }
            for llamada in llamadas
        ],
    }


def _leer_argumentos(texto: str | None) -> dict:
    """Convierte el JSON de argumentos que envía el modelo en un diccionario."""
    try:
        datos = json.loads(texto or "{}")
    except json.JSONDecodeError:
        return {}
    return datos if isinstance(datos, dict) else {}


def _ejecutar(funcion, argumentos: dict) -> dict:
    """Ejecuta la herramienta. Si los argumentos no coinciden, devuelve un error claro."""
    try:
        return funcion(**argumentos)
    except TypeError:
        return {"ok": False, "error": "El modelo envió argumentos inválidos a la herramienta."}


def _cerrar(solicitud_id: str, estado: str, mensaje: str, **extra) -> dict:
    """Registra la respuesta final y la devuelve."""
    registro.registrar(solicitud_id, "respuesta", estado=estado, mensaje=mensaje)
    return {"solicitud_id": solicitud_id, "estado": estado, "mensaje": mensaje, **extra}