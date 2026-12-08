# Opiniómetro de Restaurantes

Clasificación de sentimiento (positivo / negativo) de reseñas de restaurantes en español,
con Naive Bayes y Regresión Logística sobre TF-IDF. Proyecto integrador de Tópicos y
Programación Avanzada.

**Resultado:** Regresión Logística con F1 macro 0,93 en el conjunto de prueba (la línea base,
que siempre dice "positivo", saca 0,48). Detalle en `docs/resultados_experimentos.md`.

## Requisitos

- Python 3.14 (probado con 3.14.2)
- Conexión a internet la primera vez (descarga del dataset, de NLTK y de spaCy)

## Instalación desde cero

```bash
git clone https://github.com/MelissaSanchez20/Opiniometro_Agente_IA.git
cd Opiniometro_Agente_IA

python -m venv .venv
source .venv/bin/activate          # En Windows: .venv\Scripts\activate

pip install -r requirements.txt
python -m nltk.downloader stopwords
python -m spacy download es_core_news_sm
```

## Entrenar el modelo (un solo comando)

```bash
python -m src.models.train
```

Descarga y prepara el dataset Rest-Mex si falta, entrena el modelo de `params.yaml`, guarda el
pipeline completo en `artifacts/model.joblib`, evalúa en el conjunto de prueba y exporta
`artifacts/metrics.json`, que lee la API. Tarda unos minutos la primera vez (preprocesa unas
80 mil reseñas); las siguientes veces usa una caché.

Opciones:

```bash
python -m src.models.train --sin-evaluar          # solo entrena y guarda el modelo
python -m src.models.train --repetir-evaluacion   # vuelve a usar el conjunto de prueba (con motivo)
```

El conjunto de prueba se usa una sola vez: si ya se evaluó con la misma configuración, el
comando reutiliza los resultados guardados.

## Levantar la API

```bash
uvicorn api.main:app --reload
```

Documentación interactiva: http://127.0.0.1:8000/docs

| Endpoint | Para qué sirve |
|---|---|
| `POST /api/v1/predict` | Clase, probabilidad y preprocesamiento paso a paso de una reseña |
| `POST /api/v1/predict/csv` | Predicción de un archivo CSV con varias reseñas |
| `POST /api/v1/predict/csv/export` | Descarga del CSV con la clase y la probabilidad agregadas |
| `GET /api/v1/metrics` | Métricas del modelo en producción |
| `GET /api/v1/metrics/compare` | Comparación con Naive Bayes y la línea base |
| `GET /api/v1/health` | Estado del servicio y del modelo |

Si `artifacts/model.joblib` no existe, la API usa un modelo heurístico de respaldo y
`/health` lo indica (`tipo_modelo`). Para usar el modelo real, ejecuta antes el entrenamiento.

## Frontend

Con la API ya encendida, abre otra terminal y ejecuta:

```
cd frontend
npm install
npm run dev
```

Abre en el navegador la dirección que muestra la terminal (normalmente `http://localhost:5173`).

## Pruebas

```bash
pytest -q
```

## Estructura

- `api/`: backend FastAPI (rutas, esquemas Pydantic y servicio de predicción).
- `src/nlp/`: pipeline de NLP (normalización, tokenización, stop words que conservan negaciones, stemming y lematización).
- `src/data/`: preparación del dataset.
- `src/models/`: entrenamiento, validación cruzada, evaluación y análisis de errores.
- `frontend/`: interfaz web.
- `data/`: datos (el CSV crudo no se sube; ver `data/README.md`).
- `notebooks/`: análisis exploratorio y normalización.
- `artifacts/`: modelo y métricas generados por el entrenamiento (no se suben a git).
- `docs/`: informes y resultados de los experimentos.
- `tests/`: pruebas automatizadas.
- `params.yaml`: parámetros de todo el experimento (semilla, TF-IDF, modelo final).

## Reproducibilidad

El preprocesamiento de texto viaja dentro del pipeline guardado (`preprocess → tfidf → model`):
el entrenamiento y la API usan exactamente el mismo código. La semilla es 42 y las versiones de
las librerías están fijadas en `requirements.txt`.

## Agente de IA (proyecto final individual)

Este repositorio es el proyecto individual de **Melissa Sanchez Cuellar**. Parte del proyecto del
primer parcial, identificado con la etiqueta `base-parcial1` (commit `c663dee`, merge del PR #21), y
le agrega un **asistente de respuesta a reseñas**: usa el modelo de Regresión Logística como
herramienta, decide la ruta con un modelo de lenguaje (Groq) y pide aprobación humana antes de
guardar una respuesta.

Documentación: `docs/agente_caso_de_uso.md` (caso de uso), `docs/Informe_Agente_IA.pdf` (informe técnico)
y `docs/evidencias/casos_prueba.md` (casos de prueba con su registro de ejecución).

### Instalación

```bash
git clone https://github.com/MelissaSanchez20/Opiniometro_Agente_IA.git
cd Opiniometro_Agente_IA

python -m venv venv
venv\Scripts\activate              

pip install -r requirements.txt
python -m nltk.downloader stopwords
python -m spacy download es_core_news_sm
python -m src.models.train         

cd frontend
npm ci
cd ..
```

Probado con Python 3.14.2 en Windows.

### Configuración

Copia `.env.example` como `.env` (en Windows: `copy .env.example .env`) y completa tu clave gratuita
de https://console.groq.com:

| Variable | Para qué sirve |
|---|---|
| `GROQ_API_KEY` | Clave de Groq (obligatoria) |
| `GROQ_MODEL` | Modelo de lenguaje (por defecto `openai/gpt-oss-120b`) |
| `OPINIOMETRO_API_URL` | Dirección de la API del primer parcial (por defecto `http://127.0.0.1:8000`) |

El archivo `.env` está en `.gitignore` y nunca se sube.

### Ejecución (dos terminales)

```bash
# Terminal 1: backend
uvicorn api.main:app --reload

# Terminal 2: frontend
cd frontend
npm run dev
```

Abre http://localhost:5173 y entra a la pestaña **Asistente IA**.

| Endpoint | Para qué sirve |
|---|---|
| `POST /api/v1/agente/mensaje` | El agente decide la ruta, usa las herramientas y propone una respuesta |
| `POST /api/v1/agente/decision` | Human in the loop: aprobar, editar o rechazar la respuesta pendiente |

### Pruebas y evidencia

```bash
python -m pytest -q                
python -m scripts.ejecutar_casos    
```

El segundo comando regenera `docs/evidencias/casos_prueba.md`.

### Dónde está el código del agente

- `src/agente/`: `llm.py` (cliente de Groq), `router.py` (elige la ruta), `herramientas.py`
  (envuelven la API del primer parcial), `agente.py` (especialistas, Tool use y límites),
  `aprobacion.py` (Human in the loop) y `registro.py` (log en `artifacts/agente/registro.jsonl`).
- `api/routers/agente.py`: endpoints del agente.
- `frontend/src/components/AsistenteResenas.jsx`: pestaña del asistente.
## Autoría

Ver `CONTRIBUCIONES.md`. Uso de asistentes de IA declarado en la sección 7 de `docs/Informe_Agente_IA.pdf`.