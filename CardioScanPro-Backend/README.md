# CardioScanPro - Backend API 🎛️

Este es el módulo del backend para **CardioScanPro**, una API REST de inferencia de ECG y estratificación de riesgo clínico desarrollada en **FastAPI**.

El backend se encarga de:
1.  **Inferencia de IA**: Recibir imágenes de ECG en Base64, procesarlas e identificar anomalías utilizando un modelo de redes neuronales convolucionales exportado a **ONNX** (`best_model_mixto_real.onnx`).
2.  **Evaluación Clínica de Riesgo**: Analizar los signos y síntomas clínicos del paciente junto con el resultado de la IA para calcular un puntaje de riesgo integrado y proporcionar recomendaciones dinámicas.
3.  **Archivado de Resultados**: Almacenar en disco las imágenes de ECG analizadas y sus reportes estructurados correspondientes en formato JSON, organizados por clase predictiva.

---

## 🛠️ Tecnologías Utilizadas

*   **FastAPI**: Framework web asíncrono y de alto rendimiento.
*   **ONNX Runtime**: Motor optimizado para la ejecución rápida de modelos de Deep Learning.
*   **OpenCV (python-headless)**: Decodificación y procesamiento básico de imágenes.
*   **Pydantic & Dataclasses**: Validación estricta de esquemas de datos y peticiones.
*   **Uvicorn / Gunicorn**: Servidores ASGI de producción.

---

## 📁 Estructura del Proyecto

```text
CardioScanPro-Backend/
├── app/
│   ├── api/                 # Endpoints y routers de la API (ecg.py)
│   ├── core/                # Configuración global, variables de entorno y risk_config.json
│   ├── domain/              # Modelos de aprendizaje automático y pesos del modelo ONNX
│   ├── models/              # Esquemas de entrada/salida de Pydantic
│   ├── services/            # Lógica de negocio (inference_service, risk_service, preprocess)
│   └── main.py              # Inicialización de la aplicación FastAPI y middlewares
├── scripts/                 # Scripts auxiliares para tests y preprocesamiento de datos
├── requirements.txt         # Dependencias del sistema
├── documentacion_riesgo.md  # Detalle matemático y de reglas del motor de riesgo
└── README.md                # Esta guía de uso
```

---

## ⚙️ Requisitos y Configuración

El proyecto requiere **Python 3.10+**.

### 1. Variables de Entorno (`.env`)
Crea un archivo `.env` en la raíz del backend con los siguientes parámetros opcionales:
```ini
# Puerto y host del servidor
PORT=8000

# Ruta absoluta o relativa donde se archivarán los resultados (.png y .json)
PROJECT_ROOT=C:\Users\usuario\Desktop\CardioScanPro\results

# Orígenes permitidos para CORS (por defecto * para desarrollo)
ALLOWED_ORIGINS=*

# Ruta del modelo de IA ONNX y sus etiquetas
MODEL_PATH=app/domain/models/c7/best_model_mixto_real.onnx
LABELS_PATH=app/domain/models/c7/labels.json

# Activar visualización y listado de peticiones crudas en consola
DEBUG_REQUEST_DUMP=true
```

### 2. Instalación del Entorno Virtual (Venv)
En tu terminal, navega a la carpeta del backend y ejecuta:
```bash
# Crear entorno virtual
python -m venv .venv

# Activar el entorno virtual (Windows)
.venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt
```

---

## 🚀 Ejecución del Servidor

Con el entorno virtual activado, levanta la aplicación en modo desarrollo:
```bash
uvicorn app.main:app --reload
```
La API estará disponible en `http://localhost:8000`. Puedes acceder a la documentación interactiva en `http://localhost:8000/docs`.

---

## 🧠 Motor de Estratificación de Riesgo (`RiskService`)

La evaluación clínica calcula un puntaje acumulativo ($S_{total}$) y lo compara con umbrales configurables en [risk_config.json](file:///c:/Users/usuario/Desktop/CardioScanPro/CardioScanPro-Backend/app/core/risk_config.json):
*   **Bajo Riesgo**: $S_{total} < 5$
*   **Riesgo Moderado**: $5 \le S_{total} < 10$
*   **Alto Riesgo**: $S_{total} \ge 10$

El cálculo base suma los siguientes parámetros:
*   **Clase de ECG** (multiplicado por la confianza del modelo de IA).
*   **Síntoma principal** (dolor precordial, disnea, síncope, palpitaciones o mareos).
*   **Tipo de inicio** (súbito / progresivo).
*   **Medicación cardiovascular activa** (sí / no).
*   **Edad** del paciente (por rangos etarios).
*   **Cantidad de antecedentes** cardiovasculares.
*   **Otras condiciones de salud agudas** (fiebre, anemia, hipoxia, consumo de sustancias).

Para un desglose matemático y detallado de las reglas condicionales de control clínico, lee [documentacion_riesgo.md](file:///c:/Users/usuario/Desktop/CardioScanPro/CardioScanPro-Backend/documentacion_riesgo.md).

---

## 🔌 Endpoints de la API

| Endpoint | Método | Descripción |
| :--- | :--- | :--- |
| `/api/health` | `GET` | Verifica el estado del servidor y si el modelo ONNX está cargado. |
| `/api/predict` | `POST` | Inferencia directa sobre imagen Base64 (retorna clases y probabilidades). |
| `/api/analyze` | `POST` | **Endpoint Principal**. Inferencia de IA + Evaluación de riesgo clínico + Archivado local. |
| `/api/results/list` | `GET` | Lista todos los reportes guardados clasificados por carpetas de diagnóstico. |
| `/api/results/class/{class_name}` | `GET` | Lista los archivos guardados pertenecientes a una clase particular. |
| `/api/results/download/class/{class_name}` | `GET` | Descarga todos los reportes de una clase específica empaquetados en un archivo `.zip`. |
| `/api/results/download/all` | `GET` | Descarga la base completa de diagnósticos (PNG + JSON) en un archivo `.zip`. |

---

## 🧪 Pruebas Locales con Scripts

Puedes testear el funcionamiento de la inferencia de manera rápida sin levantar el frontend mediante un script de consola:

```bash
# Activar entorno e iniciar servidor
.venv\Scripts\activate
uvicorn app.main:app --reload

# En otra terminal, ejecuta la predicción sobre una imagen local:
python scripts/test_single.py "ruta/a/tu/imagen_de_ecg.jpg"
```
