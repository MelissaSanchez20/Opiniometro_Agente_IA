# Evidencia de pruebas del agente

Generado el 2026-12-03 01:07 con `python -m scripts.ejecutar_casos`, usando el modelo real del primer parcial y el modelo de lenguaje de Groq.

| Caso | Escenario | Estado observado | Cumple |
|---|---|---|---|
| C1 | Solicitud válida que usa el modelo del primer parcial | `pendiente_aprobacion` | Sí |
| C2 | Solicitud válida que activa otra ruta (métricas) | `completado` | Sí |
| C3 | Solicitud incompleta: el agente pide información | `necesita_informacion` | Sí |
| C4 | Solicitud fuera del alcance | `fuera_de_alcance` | Sí |
| C5 | Fallo del servicio de predicción (API apagada) | `error_servicio` | Sí |
| C6 | Human in the loop: la persona edita y aprueba la respuesta pendiente de C1 | `editada_y_aprobada` | Sí |

## C1 – Solicitud válida que usa el modelo del primer parcial

**Entrada:** Analiza esta reseña: La comida estuvo riquísima y el servicio excelente, 10/10

**Resultado esperado:** Estado pendiente_aprobacion con la clasificación real del modelo y una respuesta sugerida.

**Resultado observado:**

```json
{
  "solicitud_id": "0ef38868",
  "estado": "pendiente_aprobacion",
  "mensaje": "Revisa la respuesta sugerida antes de usarla.",
  "ruta": "analizar_resena",
  "clasificacion": {
    "ok": true,
    "sentimiento": "positivo",
    "probabilidad": 0.9999669821151304,
    "certeza_porcentaje": 100.0,
    "modelo": "Regresión Logística (TF-IDF)"
  },
  "respuesta_sugerida": "¡Muchas gracias por tus palabras! Nos alegra saber que disfrutaste tanto la comida como el servicio. ¡Esperamos volver a verte pronto!"
}
```

**Registro de ejecución:**

```json
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:06:46", "evento": "solicitud", "mensaje": "Analiza esta reseña: La comida estuvo riquísima y el servicio excelente, 10/10"}
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:06:47", "evento": "ruta", "ruta": "analizar_resena", "motivo": "El mensaje incluye el texto de una reseña para analizar"}
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:06:58", "evento": "herramienta", "nombre": "clasificar_resena", "argumentos": {"texto": "La comida estuvo riquísima y el servicio excelente, 10/10"}, "resultado": {"ok": true, "sentimiento": "positivo", "probabilidad": 0.9999669821151304, "certeza_porcentaje": 100.0, "modelo": "Regresión Logística (TF-IDF)"}}
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:06:59", "evento": "respuesta", "estado": "pendiente_aprobacion", "mensaje": "Revisa la respuesta sugerida antes de usarla."}
```

## C2 – Solicitud válida que activa otra ruta (métricas)

**Entrada:** ¿Qué tan bueno es el modelo del sistema?

**Resultado esperado:** Estado completado, ruta consultar_metricas, con las métricas reales del modelo.

**Resultado observado:**

```json
{
  "solicitud_id": "529a1114",
  "estado": "completado",
  "mensaje": "El modelo tiene una **accuracy del 98.46 %**, un **F1‑macro de 0.928** y una precisión del **95.35 %**; eso indica que clasifica muy bien la mayoría de los casos y comete pocos errores. En resumen, su rendimiento es excelente.",
  "ruta": "consultar_metricas",
  "metricas": {
    "ok": true,
    "modelo": "Regresión Logística (TF-IDF)",
    "accuracy": 0.9846,
    "f1_macro": 0.9282,
    "precision": 0.9535,
    "recall": 0.9058
  }
}
```

**Registro de ejecución:**

```json
{"solicitud_id": "529a1114", "fecha": "2026-12-03T01:06:59", "evento": "solicitud", "mensaje": "¿Qué tan bueno es el modelo del sistema?"}
{"solicitud_id": "529a1114", "fecha": "2026-12-03T01:07:00", "evento": "ruta", "ruta": "consultar_metricas", "motivo": "El usuario pregunta por la calidad y métricas del modelo del sistema"}
{"solicitud_id": "529a1114", "fecha": "2026-12-03T01:07:01", "evento": "herramienta", "nombre": "consultar_metricas", "argumentos": {}, "resultado": {"ok": true, "modelo": "Regresión Logística (TF-IDF)", "accuracy": 0.9846, "f1_macro": 0.9282, "precision": 0.9535, "recall": 0.9058}}
{"solicitud_id": "529a1114", "fecha": "2026-12-03T01:07:02", "evento": "respuesta", "estado": "completado", "mensaje": "El modelo tiene una **accuracy del 98.46 %**, un **F1‑macro de 0.928** y una precisión del **95.35 %**; eso indica que clasifica muy bien la mayoría de los casos y comete pocos errores. En resumen, su rendimiento es excelente."}
```

## C3 – Solicitud incompleta: el agente pide información

**Entrada:** Quiero analizar una reseña de un cliente

**Resultado esperado:** Estado necesita_informacion y un mensaje que pide el texto de la reseña.

**Resultado observado:**

```json
{
  "solicitud_id": "9a389a1a",
  "estado": "necesita_informacion",
  "mensaje": "Para analizar una reseña necesito el texto. Pégalo en tu mensaje, por ejemplo: «Analiza esta reseña: ...».",
  "ruta": "pedir_informacion"
}
```

**Registro de ejecución:**

```json
{"solicitud_id": "9a389a1a", "fecha": "2026-12-03T01:07:02", "evento": "solicitud", "mensaje": "Quiero analizar una reseña de un cliente"}
{"solicitud_id": "9a389a1a", "fecha": "2026-12-03T01:07:03", "evento": "ruta", "ruta": "pedir_informacion", "motivo": "El usuario desea analizar una reseña pero no ha incluido el texto de la reseña"}
{"solicitud_id": "9a389a1a", "fecha": "2026-12-03T01:07:03", "evento": "respuesta", "estado": "necesita_informacion", "mensaje": "Para analizar una reseña necesito el texto. Pégalo en tu mensaje, por ejemplo: «Analiza esta reseña: ...»."}
```

## C4 – Solicitud fuera del alcance

**Entrada:** Dame una receta de pizza

**Resultado esperado:** Estado fuera_de_alcance y un mensaje que explica qué sí puede hacer el asistente.

**Resultado observado:**

```json
{
  "solicitud_id": "6f211a7b",
  "estado": "fuera_de_alcance",
  "mensaje": "Solo puedo analizar reseñas de restaurantes y consultar las métricas del modelo. ¿Quieres que analice una reseña?",
  "ruta": "fuera_de_alcance"
}
```

**Registro de ejecución:**

```json
{"solicitud_id": "6f211a7b", "fecha": "2026-12-03T01:07:03", "evento": "solicitud", "mensaje": "Dame una receta de pizza"}
{"solicitud_id": "6f211a7b", "fecha": "2026-12-03T01:07:04", "evento": "ruta", "ruta": "fuera_de_alcance", "motivo": "El usuario solicita una receta, tema fuera del alcance del asistente"}
{"solicitud_id": "6f211a7b", "fecha": "2026-12-03T01:07:04", "evento": "respuesta", "estado": "fuera_de_alcance", "mensaje": "Solo puedo analizar reseñas de restaurantes y consultar las métricas del modelo. ¿Quieres que analice una reseña?"}
```

## C5 – Fallo del servicio de predicción (API apagada)

**Entrada:** Analiza esta reseña: La comida estuvo riquísima y el servicio excelente, 10/10  [servicio de predicción apagado]

**Resultado esperado:** Estado error_servicio y un mensaje claro, sin inventar un análisis.

**Resultado observado:**

```json
{
  "solicitud_id": "fa265ee3",
  "estado": "error_servicio",
  "mensaje": "No se pudo conectar con el servicio de predicción.",
  "ruta": "analizar_resena"
}
```

**Registro de ejecución:**

```json
{"solicitud_id": "fa265ee3", "fecha": "2026-12-03T01:07:04", "evento": "solicitud", "mensaje": "Analiza esta reseña: La comida estuvo riquísima y el servicio excelente, 10/10"}
{"solicitud_id": "fa265ee3", "fecha": "2026-12-03T01:07:05", "evento": "ruta", "ruta": "analizar_resena", "motivo": "El mensaje incluye el texto de una reseña para analizar"}
{"solicitud_id": "fa265ee3", "fecha": "2026-12-03T01:07:08", "evento": "herramienta", "nombre": "clasificar_resena", "argumentos": {"texto": "La comida estuvo riquísima y el servicio excelente, 10/10"}, "resultado": {"ok": false, "error": "No se pudo conectar con el servicio de predicción."}}
{"solicitud_id": "fa265ee3", "fecha": "2026-12-03T01:07:08", "evento": "respuesta", "estado": "error_servicio", "mensaje": "No se pudo conectar con el servicio de predicción."}
```

## C6 – Human in the loop: la persona edita y aprueba la respuesta pendiente de C1

**Entrada:** Decisión «editar» con el texto: Muchas gracias por su visita. Esperamos verle pronto.

**Resultado esperado:** Estado editada_y_aprobada y la respuesta guardada en respuestas_aprobadas.jsonl.

**Resultado observado:**

```json
{
  "solicitud_id": "0ef38868",
  "estado": "editada_y_aprobada",
  "mensaje": "Respuesta guardada."
}
```

**Registro de ejecución:**

```json
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:06:46", "evento": "solicitud", "mensaje": "Analiza esta reseña: La comida estuvo riquísima y el servicio excelente, 10/10"}
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:06:47", "evento": "ruta", "ruta": "analizar_resena", "motivo": "El mensaje incluye el texto de una reseña para analizar"}
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:06:58", "evento": "herramienta", "nombre": "clasificar_resena", "argumentos": {"texto": "La comida estuvo riquísima y el servicio excelente, 10/10"}, "resultado": {"ok": true, "sentimiento": "positivo", "probabilidad": 0.9999669821151304, "certeza_porcentaje": 100.0, "modelo": "Regresión Logística (TF-IDF)"}}
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:06:59", "evento": "respuesta", "estado": "pendiente_aprobacion", "mensaje": "Revisa la respuesta sugerida antes de usarla."}
{"solicitud_id": "0ef38868", "fecha": "2026-12-03T01:07:08", "evento": "decision", "decision": "editar", "estado": "editada_y_aprobada", "mensaje": "Respuesta guardada."}
```
