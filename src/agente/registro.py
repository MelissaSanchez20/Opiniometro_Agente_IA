"""Registro (log) del agente en formato JSON Lines.

Cada línea es un evento (solicitud, ruta, herramienta, error, respuesta).
Todas las líneas de una misma solicitud comparten el mismo solicitud_id,
lo que permite reproducir una demostración paso a paso.
"""

import json
import uuid
from datetime import datetime

from src.config import ARTIFACTS_DIR

RUTA_REGISTRO = ARTIFACTS_DIR / "agente" / "registro.jsonl"


def nueva_solicitud() -> str:
    """Genera un identificador corto para una solicitud del usuario."""
    return uuid.uuid4().hex[:8]


def registrar(solicitud_id: str, evento: str, **datos) -> None:
    """Agrega un evento al archivo de registro."""
    RUTA_REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    linea = {
        "solicitud_id": solicitud_id,
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "evento": evento,
        **datos,
    }
    with open(RUTA_REGISTRO, "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(linea, ensure_ascii=False) + "\n")