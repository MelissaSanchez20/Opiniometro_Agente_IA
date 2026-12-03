"""Human in the loop: el agente se detiene y una persona decide qué hacer.

El agente propone una respuesta para el cliente, pero NO la guarda. Queda pendiente
hasta que el usuario la apruebe, la edite o la rechace. Solo las respuestas aprobadas
o editadas se guardan en artifacts/agente/respuestas_aprobadas.jsonl.
"""

import json
from datetime import datetime

from src.agente import registro
from src.config import ARTIFACTS_DIR

RUTA_APROBADAS = ARTIFACTS_DIR / "agente" / "respuestas_aprobadas.jsonl"
DECISIONES = ("aprobar", "editar", "rechazar")
MAX_CARACTERES_EDICION = 1000

# Respuestas esperando una decisión. Se pierden si se reinicia el servidor.
PENDIENTES: dict = {}


def registrar_pendiente(solicitud_id: str, clasificacion: dict, respuesta_sugerida: str) -> None:
    """Deja una respuesta en espera de la decisión de la persona."""
    PENDIENTES[solicitud_id] = {
        "clasificacion": clasificacion,
        "respuesta_sugerida": respuesta_sugerida,
    }


def decidir(solicitud_id: str, decision: str, texto_editado: str | None = None) -> dict:
    """Aplica la decisión de la persona sobre una respuesta pendiente."""
    if decision not in DECISIONES:
        return _cerrar(
            solicitud_id, decision, "entrada_invalida",
            "La decisión debe ser aprobar, editar o rechazar.",
        )

    pendiente = PENDIENTES.get(solicitud_id)
    if pendiente is None:
        return _cerrar(
            solicitud_id, decision, "no_encontrada",
            "No hay ninguna respuesta pendiente con ese identificador.",
        )

    if decision == "rechazar":
        del PENDIENTES[solicitud_id]
        return _cerrar(
            solicitud_id, decision, "rechazada", "Respuesta rechazada. No se guardó nada."
        )

    texto = pendiente["respuesta_sugerida"]
    if decision == "editar":
        texto = (texto_editado or "").strip()
        if not texto:
            return _cerrar(
                solicitud_id, decision, "entrada_invalida",
                "Escribe el texto corregido para poder editar.",
            )
        if len(texto) > MAX_CARACTERES_EDICION:
            return _cerrar(
                solicitud_id, decision, "entrada_invalida",
                f"El texto supera los {MAX_CARACTERES_EDICION} caracteres.",
            )

    _guardar(solicitud_id, decision, pendiente["clasificacion"], texto)
    del PENDIENTES[solicitud_id]
    estado = "aprobada" if decision == "aprobar" else "editada_y_aprobada"
    return _cerrar(solicitud_id, decision, estado, "Respuesta guardada.")


def _guardar(solicitud_id: str, decision: str, clasificacion: dict, texto: str) -> None:
    """Guarda la respuesta aprobada (esta es la acción que estaba en pausa)."""
    RUTA_APROBADAS.parent.mkdir(parents=True, exist_ok=True)
    linea = {
        "solicitud_id": solicitud_id,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "decision": decision,
        "sentimiento": clasificacion["sentimiento"],
        "respuesta": texto,
    }
    with open(RUTA_APROBADAS, "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(linea, ensure_ascii=False) + "\n")


def _cerrar(solicitud_id: str, decision: str, estado: str, mensaje: str) -> dict:
    """Registra la decisión en el log del agente y devuelve el resultado."""
    registro.registrar(
        solicitud_id, "decision", decision=decision, estado=estado, mensaje=mensaje
    )
    return {"solicitud_id": solicitud_id, "estado": estado, "mensaje": mensaje}