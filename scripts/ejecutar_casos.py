"""Ejecuta los casos de prueba del agente con el modelo real y genera la evidencia.

Requisitos: la API encendida (uvicorn api.main:app) y GROQ_API_KEY en el archivo .env.
Uso, desde la raíz del proyecto:  python -m scripts.ejecutar_casos
"""

import json
from datetime import datetime

from src.agente import agente, aprobacion, herramientas, registro
from src.config import BASE_DIR

SALIDA = BASE_DIR / "docs" / "evidencias" / "casos_prueba.md"
RESENA = "Analiza esta reseña: La comida estuvo riquísima y el servicio excelente, 10/10"
URL_APAGADA = "http://127.0.0.1:9"


def _lineas_registro(solicitud_id):
    """Devuelve las líneas del registro que pertenecen a una solicitud."""
    if not registro.RUTA_REGISTRO.exists():
        return []
    lineas = registro.RUTA_REGISTRO.read_text(encoding="utf-8").splitlines()
    return [linea for linea in lineas if json.loads(linea)["solicitud_id"] == solicitud_id]


def _caso(id_, escenario, entrada, esperado, resultado, cumple):
    return {
        "id": id_,
        "escenario": escenario,
        "entrada": entrada,
        "esperado": esperado,
        "resultado": resultado,
        "cumple": cumple,
        "registro": _lineas_registro(resultado["solicitud_id"]),
    }


def ejecutar():
    casos = []

    r1 = agente.responder(RESENA)
    casos.append(
        _caso(
            "C1",
            "Solicitud válida que usa el modelo del primer parcial",
            RESENA,
            "Estado pendiente_aprobacion con la clasificación real del modelo y una respuesta sugerida.",
            r1,
            r1["estado"] == "pendiente_aprobacion" and r1["clasificacion"]["ok"],
        )
    )

    mensaje = "¿Qué tan bueno es el modelo del sistema?"
    r2 = agente.responder(mensaje)
    casos.append(
        _caso(
            "C2",
            "Solicitud válida que activa otra ruta (métricas)",
            mensaje,
            "Estado completado, ruta consultar_metricas, con las métricas reales del modelo.",
            r2,
            r2["estado"] == "completado" and r2["ruta"] == "consultar_metricas",
        )
    )

    mensaje = "Quiero analizar una reseña de un cliente"
    r3 = agente.responder(mensaje)
    casos.append(
        _caso(
            "C3",
            "Solicitud incompleta: el agente pide información",
            mensaje,
            "Estado necesita_informacion y un mensaje que pide el texto de la reseña.",
            r3,
            r3["estado"] == "necesita_informacion",
        )
    )

    mensaje = "Dame una receta de pizza"
    r4 = agente.responder(mensaje)
    casos.append(
        _caso(
            "C4",
            "Solicitud fuera del alcance",
            mensaje,
            "Estado fuera_de_alcance y un mensaje que explica qué sí puede hacer el asistente.",
            r4,
            r4["estado"] == "fuera_de_alcance",
        )
    )

    url_original = herramientas.API_URL
    herramientas.API_URL = URL_APAGADA
    try:
        r5 = agente.responder(RESENA)
    finally:
        herramientas.API_URL = url_original
    casos.append(
        _caso(
            "C5",
            "Fallo del servicio de predicción (API apagada)",
            RESENA + "  [servicio de predicción apagado]",
            "Estado error_servicio y un mensaje claro, sin inventar un análisis.",
            r5,
            r5["estado"] == "error_servicio",
        )
    )

    texto = "Muchas gracias por su visita. Esperamos verle pronto."
    r6 = aprobacion.decidir(r1["solicitud_id"], "editar", texto)
    casos.append(
        _caso(
            "C6",
            "Human in the loop: la persona edita y aprueba la respuesta pendiente de C1",
            f"Decisión «editar» con el texto: {texto}",
            "Estado editada_y_aprobada y la respuesta guardada en respuestas_aprobadas.jsonl.",
            r6,
            r6["estado"] == "editada_y_aprobada",
        )
    )
    return casos


def escribir_informe(casos):
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")
    texto = [
        "# Evidencia de pruebas del agente",
        "",
        f"Generado el {fecha} con `python -m scripts.ejecutar_casos`, "
        "usando el modelo real del primer parcial y el modelo de lenguaje de Groq.",
        "",
        "| Caso | Escenario | Estado observado | Cumple |",
        "|---|---|---|---|",
    ]
    for c in casos:
        cumple = "Sí" if c["cumple"] else "No"
        texto.append(f"| {c['id']} | {c['escenario']} | `{c['resultado']['estado']}` | {cumple} |")

    for c in casos:
        texto += [
            "",
            f"## {c['id']} – {c['escenario']}",
            "",
            f"**Entrada:** {c['entrada']}",
            "",
            f"**Resultado esperado:** {c['esperado']}",
            "",
            "**Resultado observado:**",
            "",
            "```json",
            json.dumps(c["resultado"], ensure_ascii=False, indent=2),
            "```",
            "",
            "**Registro de ejecución:**",
            "",
            "```json",
            *c["registro"],
            "```",
        ]
    SALIDA.write_text("\n".join(texto) + "\n", encoding="utf-8")


if __name__ == "__main__":
    casos = ejecutar()
    escribir_informe(casos)
    for c in casos:
        print(c["id"], c["resultado"]["estado"], "OK" if c["cumple"] else "REVISAR")
    print("Evidencia guardada en", SALIDA)