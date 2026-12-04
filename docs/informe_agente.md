# Informe técnico – Agente de IA para el Opiniómetro de Restaurantes

**Autora:** Melissa Sanchez Cuellar · **Materia:** Tópicos y Programación Avanzada (UAGRM)
**Repositorio:** https://github.com/MelissaSanchez20/Opiniometro_Agente_IA
**Versión base:** etiqueta `base-parcial1` (commit `c663dee`, proyecto del primer parcial)

## 1. Caso de uso

**Asistente de respuesta a reseñas.** El dueño de un restaurante escribe un mensaje en la pestaña
*Asistente IA* de la aplicación web. El agente decide qué hacer: analizar una reseña con el modelo
del primer parcial, consultar las métricas del modelo, pedir la reseña si falta o rechazar un tema
fuera de alcance.

- **Entrada:** un mensaje de texto del usuario (puede incluir una reseña en español).
- **Resultado verificable:** el sentimiento y la certeza **del modelo real** (Regresión Logística,
  F1 macro 0,928), una respuesta sugerida para el cliente y un registro de lo ocurrido.
- **Servicio original como herramienta:** el agente llama por HTTP a `POST /api/v1/predict` y
  `GET /api/v1/metrics`; la clasificación que se muestra es la devuelta por el modelo, no la redactada
  por el modelo de lenguaje.

## 2. Flujo del agente

```mermaid
flowchart TD
    U["Usuario: mensaje en la pestaña Asistente IA"] --> V{"Validar entrada"}
    V -->|"vacío o muy largo"| E1["entrada_invalida"]
    V -->|"válida"| R["Router: el modelo de lenguaje elige la ruta"]
    R -->|"analizar_resena"| A["Especialista de análisis"]
    R -->|"consultar_metricas"| M["Especialista de métricas"]
    R -->|"pedir_informacion"| P["Pide el texto de la reseña"]
    R -->|"fuera_de_alcance"| F["Rechaza con un mensaje claro"]
    A -->|"Tool use"| T1["clasificar_resena: POST /api/v1/predict"]
    M -->|"Tool use"| T2["consultar_metricas: GET /api/v1/metrics"]
    T1 --> S{"¿El servicio responde?"}
    S -->|"no"| E2["error_servicio: mensaje claro"]
    S -->|"sí"| G["El modelo de lenguaje redacta la respuesta sugerida"]
    G --> H["Human in the loop: pendiente_aprobacion"]
    H -->|"aprobar o editar"| OK["Se guarda en respuestas_aprobadas.jsonl"]
    H -->|"rechazar"| NO["No se guarda nada"]
    T2 --> C["Respuesta con las métricas: completado"]
```

## 3. Patrones de diseño agéntico elegidos

| Patrón | Dónde interviene | Por qué se eligió |
|---|---|---|
| **7. Router y especialistas** | `src/agente/router.py` (`elegir_ruta`) y `src/agente/agente.py` (`responder` y un especialista por ruta) | La aplicación tiene tareas distintas (analizar, métricas, pedir datos, rechazar). Separar la decisión de la ejecución hace al agente fácil de probar y de explicar. |
| **1. Tool use** | `src/agente/herramientas.py`, `DEFINICIONES` y `_usar_herramientas` en `agente.py` | Es la forma de integrar el servicio del primer parcial: el modelo pide una herramienta con argumentos definidos, y solo se permiten las de su ruta. |
| **9. Human in the loop** | `src/agente/aprobacion.py`, `POST /api/v1/agente/decision` y `AsistenteResenas.jsx` | Una respuesta a un cliente no debe salir sin revisión, y el clasificador puede equivocarse (ver sección 6). La persona aprueba, edita o rechaza antes de que se guarde. |

**Patrones que no se usaron:** Planning y Plan-and-Execute no hacen falta porque cada ruta requiere una
o dos herramientas; ReAct y Prompt chaining quedan fuera por la misma razón; CodeAct añade riesgo
de ejecutar código sin beneficio; Paralelización no aplica porque no hay tareas independientes.

## 4. Límites y registro

| Medida | Dónde |
|---|---|
| Validación de la entrada (no vacía, máximo 2000 caracteres) | `responder` |
| Máximo 2 llamadas a herramientas por solicitud | `MAX_LLAMADAS_HERRAMIENTAS` |
| Solo se permiten las herramientas de cada ruta | `_usar_herramientas` |
| Argumentos validados y errores controlados, con tiempo límite de 10 s | `herramientas.py`, `_ejecutar` |
| Temperatura 0 en el modelo de lenguaje para respuestas más repetibles | `llm.py` |
| Si el router responde algo inválido, usa `fuera_de_alcance` | `router.py` |
| Registro de solicitud, ruta, herramientas, resultados, errores, respuesta y decisión | `registro.py` → `artifacts/agente/registro.jsonl` |

## 5. Pruebas y evidencias

Los 6 casos se ejecutan con el modelo real y el modelo de lenguaje de Groq. Cada uno incluye entrada,
resultado esperado, resultado observado y registro de ejecución en
`docs/evidencias/casos_prueba.md` (se regenera con `python -m scripts.ejecutar_casos`).

| Caso | Escenario | Resultado esperado | Resultado observado |
|---|---|---|---|
| C1 | Solicitud válida que usa el modelo del primer parcial | `pendiente_aprobacion` con clasificación real | `pendiente_aprobacion` ✔ |
| C2 | Solicitud válida que activa otra ruta (métricas) | `completado` con las métricas reales | `completado` ✔ |
| C3 | Solicitud incompleta | `necesita_informacion` | `necesita_informacion` ✔ |
| C4 | Fuera del alcance | `fuera_de_alcance` | `fuera_de_alcance` ✔ |
| C5 | Fallo del servicio de predicción (API apagada) | `error_servicio` con mensaje claro | `error_servicio` ✔ |
| C6 | Human in the loop: se edita y aprueba | `editada_y_aprobada` | `editada_y_aprobada` ✔ |

Además hay 91 pruebas automáticas (`pytest`) con un modelo de lenguaje falso, que no gastan cuota.

## 6. Limitaciones

- **El clasificador se pone demasiado seguro con reseñas mixtas.** Ejemplo: "la atención fue lenta,
  pero la comida estuvo muy rica. No volveré." se clasifica como positiva con 95 % de certeza. Se
  mitigó pidiendo al agente que reconozca las quejas al redactar y con el paso de aprobación humana.
- Las respuestas pendientes viven en memoria: si se reinicia el servidor, se pierden.
- El nivel gratuito de Groq tiene límites diarios y por minuto.
- Aunque la temperatura es 0, el modelo de lenguaje puede variar su redacción entre ejecuciones.

## 7. Declaración de uso de asistentes de IA

Durante el desarrollo se usó **Claude (Anthropic)** como asistente para proponer la arquitectura,
guiar la implementación paso a paso, escribir el código del agente y sus pruebas, y redactar la
documentación. La autora ejecutó cada paso, probó el sistema y revisó los resultados. El agente en sí
usa un modelo de lenguaje de **Groq** (`openai/gpt-oss-120b`) en tiempo de ejecución.

## 8. Referencias

- Enunciado del proyecto final (Tópicos y Programación Avanzada, UAGRM).
- Rest-Mex 2025, IberLEF 2025: dataset de reseñas de TripAdvisor usado en el primer parcial.
- Documentación de Groq: https://console.groq.com/docs
- Documentación de FastAPI: https://fastapi.tiangolo.com