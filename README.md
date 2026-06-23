# CardioScanPro 🫀

**CardioScanPro** es un sistema inteligente de diagnóstico y estratificación de riesgo cardiovascular en tiempo real. Combina un modelo de Inteligencia Artificial (redes neuronales convolucionales optimizadas en formato ONNX) con un sistema experto clínico basado en reglas y puntajes clínicos, diseñado para asistir a profesionales de la salud en la toma de decisiones rápidas ante lecturas de electrocardiogramas (ECG).

El sistema permite escanear un ECG impreso con la cámara de un dispositivo móvil, clasificar el patrón electrocardiográfico y evaluar el nivel de riesgo cardiovascular del paciente combinando antecedentes y síntomas clínicos.

---

## 🏗️ Arquitectura del Sistema

El proyecto está compuesto por dos módulos principales que se comunican entre sí a través de una API REST:

```mermaid
graph TD
    A[Dispositivo Móvil / Navegador Web] -->|1. Captura ECG + Datos Clínicos| B[CardioScanPro Frontend]
    B -->|2. POST /api/analyze| C[CardioScanPro Backend]
    C -->|3. Clasificación de ECG| D[Modelo IA ONNX - MobileNetV4]
    C -->|4. Ponderación + Reglas Clínicas| E[Motor de Riesgo - RiskService]
    C -->|5. Guardado de Resultados| F[Almacenamiento Local / Archivos]
    C -->|6. Retorna Reporte Clínico| B
    B -->|7. Compartir Reporte| G[WhatsApp / Compartir Nativo]
```

### Módulos del Repositorio:
1.  **[CardioScanPro-Frontend](file:///c:/Users/usuario/Desktop/CardioScanPro/CardioScanPro-Frontend/)**: Aplicación móvil/web construida en **React + TypeScript + Vite** y empaquetada con **Capacitor** para ejecutarse de forma nativa en dispositivos Android e iOS. Cuenta con integración de escáner de documentos inteligente y preprocesamiento de imágenes con **OpenCV.js**.
2.  **[CardioScanPro-Backend](file:///c:/Users/usuario/Desktop/CardioScanPro/CardioScanPro-Backend/)**: Servidor API REST desarrollado en **FastAPI** (Python). Ejecuta la inferencia de la IA utilizando **ONNX Runtime** y procesa la evaluación clínica mediante un motor de reglas altamente parametrizable (`risk_config.json`).

---

## 🛠️ Tecnologías Principales

*   **Frontend**: React 19, TypeScript, Vite, Capacitor (Android/iOS), OpenCV.js (procesamiento local de imagen), `@capacitor-mlkit/document-scanner`.
*   **Backend**: Python 3.10+, FastAPI, ONNX Runtime (para inferencia del modelo `.onnx`), OpenCV (Python), Pydantic, Gunicorn/Uvicorn.
*   **Modelo de IA**: MobileNetV4 / Red convolucional customizada, optimizada para clasificación de 4 clases de ECG:
    *   `Normal` (Normal)
    *   `Latido Anormal` (`Abnormal_Heartbeat`)
    *   `Infarto de Miocardio` (`Infarction`)
    *   `Antecedente de Infarto` (`History_MI`)

---

## 🚀 Inicio Rápido

Para levantar el entorno completo de forma local, sigue las instrucciones detalladas de cada módulo:

1.  **Backend**: Configuración y ejecución de la API de inferencia. Consulta el **[README del Backend](file:///c:/Users/usuario/Desktop/CardioScanPro/CardioScanPro-Backend/README.md)**.
2.  **Frontend**: Configuración y ejecución de la aplicación móvil. Consulta el **[README del Frontend](file:///c:/Users/usuario/Desktop/CardioScanPro/CardioScanPro-Frontend/README.md)**.

### Configuración del Túnel de Desarrollo (ngrok)
Para probar la aplicación móvil nativa con el servidor backend ejecutándose en tu PC local:
1.  Levanta tu frontend en el puerto `5173` y tu backend en el puerto `8000`.
2.  Crea un archivo `ngrok.yml` en tu directorio local de ngrok:
    ```yaml
    version: 2
    authtoken: TU_TOKEN_DE_NGROK
    tunnels:
      frontend:
        proto: http
        addr: 5173
      backend:
        proto: http
        addr: 8000
    ```
3.  Ejecuta el túnel simultáneo:
    ```bash
    ngrok start --all
    ```
4.  Configura la URL generada del backend en las variables de entorno del frontend (`VITE_API_URL`).

---

## 🔒 Privacidad y Almacenamiento

El backend de **CardioScanPro** archiva de forma estructurada cada análisis exitoso para auditoría médica y fines de investigación:
*   Las imágenes se guardan como archivos PNG en carpetas divididas por clase (`PROJECT_ROOT/<Clase>/`).
*   Los datos del paciente y el reporte de diagnóstico detallado se archivan en formato JSON asociado.
*   El backend incluye endpoints protegidos para listar, visualizar y descargar estos reportes en formato comprimido ZIP de forma masiva.
