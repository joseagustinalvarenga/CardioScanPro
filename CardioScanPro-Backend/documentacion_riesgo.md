# Documentación Técnica: Servicio de Estratificación de Riesgo Cardiovascular

## 1. Descripción General

El **Servicio de Riesgo (`RiskService`)** es un componente del backend diseñado para estratificar el riesgo cardiovascular de un paciente combinando el resultado de la predicción del modelo de Inteligencia Artificial (MobileNetV4 para ECG) con variables clínicas ingresadas por el usuario.

El sistema utiliza un enfoque híbrido de **Sistema Experto Basado en Reglas y Puntajes (Scoring)**, configurable dinámicamente mediante un archivo JSON, lo que permite ajustar la sensibilidad y especificidad clínica sin necesidad de recompilar o modificar el código fuente.

## 2. Arquitectura de la Solución

### 2.1. Componentes Principales

*   **`RiskService`**: Clase principal encargada de la lógica de evaluación. Carga la configuración al inicio y expone el método `evaluate(req: ClinicalRequest) -> ClinicalResult`.
*   **`ClinicalRequest`**: Modelo de datos (Data Class) que normaliza la entrada, incluyendo la clase predicha por la IA, la confianza del modelo, edad, síntomas, antecedentes y medicación.
*   **`risk_config.json`**: Archivo de configuración que define los pesos, umbrales y reglas de negocio.

### 2.2. Flujo de Datos

1.  El endpoint `/analyze` recibe la imagen del ECG y los datos clínicos.
2.  El modelo de IA procesa la imagen y retorna una clase (`model_label`) y un nivel de confianza (`model_confidence`).
3.  Se instancia `ClinicalRequest` con estos datos.
4.  `RiskService.evaluate()` procesa la solicitud:
    *   Calcula un puntaje base sumando pesos ponderados.
    *   Evalúa reglas condicionales complejas.
    *   Determina el nivel de riesgo (`ALTO`, `MODERADO`, `BAJO`) comparando el puntaje final con los umbrales definidos.
5.  Se retorna un `ClinicalResult` con el nivel de riesgo, una recomendación clínica y una explicación detallada del cálculo (trazabilidad).

## 3. Lógica de Cálculo de Riesgo

El puntaje total ($S_{total}$) se calcula sumando los aportes de diferentes dimensiones:

$$ S_{total} = S_{ECG} + S_{Sintomas} + S_{Inicio} + S_{Med} + S_{Edad} + S_{Ant} + S_{Reglas} $$

### 3.1. Ponderación por Confianza (IA)
El puntaje de la clase de ECG no es estático; se pondera por la confianza de la predicción del modelo para reflejar la incertidumbre:

$$ S_{ECG} = Peso_{Base}(Clase) \times Confianza_{IA} $$

*Ejemplo*: Si `Abnormal_Heartbeat` tiene un peso base de 4 y el modelo predice con 50% de confianza: $4 \times 0.5 = 2.0$ puntos.

### 3.2. Bandas de Edad
El sistema soporta rangos de edad configurables con límites mínimos y máximos:
*   Edad < 50: +1 punto.
*   Edad >= 50: +2 puntos.
*   Edad >= 65: +3 puntos (Prioridad por especificidad).

### 3.3. Motor de Reglas
Permite definir lógica condicional avanzada en el JSON (`reglas`):
*   **Condiciones (`when`)**: Evaluadas sobre cualquier campo (ej. `clase_ecg`, `sintomaPrincipal`, `antecedentes`).
*   **Acciones**:
    *   `add`: Sumar puntos extra (ej. "+3 si hay ECG Anormal + Dolor Súbito").
    *   `force_level`: Forzar un nivel de riesgo ignorando el puntaje (ej. "Infarcto fuerza riesgo ALTO").

## 4. Configuración (risk_config.json)

El comportamiento se define íntegramente en este archivo. Estructura:

```json
{
  "thresholds": { "alto_min": 10, "moderado_min": 5 },
  "pesos": {
    "clase_ecg": { "Infarction": 8, "Abnormal_Heartbeat": 4, ... },
    "sintomaPrincipal": { "dolor_precordial": 4, ... },
    "edad_bandas": [ ... ]
  },
  "reglas": [ ... ]
}
```

## 5. Trazabilidad y Explicabilidad

El sistema genera un log detallado ("Explicación") que acompaña al resultado, fundamental para la validación médica y auditoría.

*Ejemplo de Salida:*
> **Nivel**: MODERADO
> **Explicación**: Score Total: 6.0. Detalle: ECG Abnormal_Heartbeat (Base 4 * Conf 1.00) (+4.00); Edad >= 50 (50 años) (+2)

## 6. Tecnologías Utilizadas
*   **Python 3.10+**: Lenguaje base.
*   **FastAPI**: Framework para la exposición del servicio.
*   **Pydantic / Dataclasses**: Validación y modelado de datos.
*   **JSON**: Formato de intercambio de configuración.
