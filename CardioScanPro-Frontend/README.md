# CardioScanPro - Frontend App 📱

Este es el módulo de la aplicación móvil de **CardioScanPro**, una aplicación web híbrida construida con **React, TypeScript, Vite** y empaquetada como app nativa Android utilizando **Capacitor**.

Permite a los profesionales de la salud:
1.  **Formulario Clínico**: Ingresar los datos de filiación del paciente, antecedentes, síntomas y medicaciones en un formulario dinámico de 3 pasos.
2.  **Captura y Escaneo de ECG**: Capturar el electrocardiograma impreso en papel mediante la cámara del móvil usando un escáner inteligente de documentos (`@capacitor-mlkit/document-scanner`) o subiendo una imagen desde la galería.
3.  **Procesamiento y Filtro**: Mejorar la legibilidad del ECG impreso opcionalmente con filtros de blanco y negro adaptativos de **OpenCV.js** en el lado del cliente.
4.  **Diagnóstico y Riesgo Integrado**: Visualizar la respuesta combinada de la IA (clasificación y confianza) y el score clínico del paciente con su correspondiente nivel de riesgo (Bajo, Moderado o Alto).
5.  **Reporte Compartido**: Compartir la hoja de ruta y el diagnóstico completo mediante WhatsApp o las herramientas nativas del sistema operativo.

---

## 🛠️ Tecnologías Utilizadas

*   **React 19 & TypeScript**: Framework para la interfaz y lógica.
*   **Vite**: Bundler ultra rápido para el desarrollo frontend.
*   **Capacitor 7**: Framework multiplataforma para compilar y ejecutar código web en Android nativo.
*   **Capacitor ML Kit Document Scanner**: Mapea funciones nativas de escaneo inteligente de documentos de Google ML Kit para recortar y enderezar automáticamente la captura del ECG.
*   **OpenCV.js**: Procesamiento digital de señales e imágenes para mejorar el contraste de los trazos del ECG antes de enviarlo a la API.

---

## 📁 Estructura del Módulo

*   **`camera-app/`**: Directorio principal que contiene el proyecto React y la configuración nativa de Capacitor.
    *   **`camera-app/src/App.tsx`**: Contiene la lógica completa de las pantallas (Bienvenida, Formulario de Paciente, Flujo de Cámara, Visualización de Resultados, Configuración de Médico y Conectividad).
    *   **`camera-app/android/`**: Proyecto nativo de Android generado por Capacitor para abrir en Android Studio.
    *   **`camera-app/public/`**: Assets públicos, incluyendo el script de OpenCV.js para procesamiento opcional en web.

---

## 🚀 Instalación y Desarrollo Local

### 1. Requisitos
*   **Node.js** (versión 18 o superior).
*   **npm** (incluido con Node.js).
*   **Android Studio** (si deseas compilar para dispositivos Android físicos o emuladores).

### 2. Instalación de Dependencias
Navega a la carpeta principal del frontend e instala las librerías:
```bash
cd camera-app
npm install
```

### 3. Configuración del Servidor Backend (`.env`)
Para que el frontend sepa a qué API enviar el ECG a analizar, crea un archivo `.env` en `camera-app/.env` y define la URL pública o local del backend:
```ini
# URL de desarrollo local (si usas navegador web en la misma PC)
VITE_API_URL=http://localhost:8000

# URL de ngrok (obligatorio si estás probando la app en un teléfono físico conectado a tu backend local)
# VITE_API_URL=https://tu-subdominio-ngrok.ngrok-free.app
```

### 4. Ejecutar el Servidor de Desarrollo
Para probar en un navegador web:
```bash
npm run dev -- --host 0.0.0.0 --port 5173
```
*El parámetro `--host 0.0.0.0` permite que otros dispositivos en tu misma red local (como tu teléfono) puedan acceder usando la IP de tu computadora (ejemplo: `http://192.168.1.15:5173`).*

---

## 📱 Compilación para Android Nativo

Para generar el archivo APK o instalar directamente la app en tu teléfono Android de prueba:

1.  **Construir el proyecto web**:
    ```bash
    npm run build
    ```
2.  **Sincronizar el build con la carpeta de Android nativa**:
    ```bash
    npx cap sync
    ```
3.  **Abrir el proyecto en Android Studio**:
    ```bash
    npx cap open android
    ```
4.  Desde Android Studio, conecta tu celular con la depuración USB activa y haz clic en **Run app** (o genera la APK firmada desde `Build > Build Bundle(s) / APK(s) > Build APK(s)`).

---

## 🌐 Pruebas Móviles en Red Externa (Túnel ngrok)

Cuando compilas la app nativa en el móvil, este no puede comunicarse con `localhost:8000`. Debes exponer tanto el frontend como el backend utilizando **ngrok**:

1.  Inicia tus servidores locales:
    *   Backend en puerto `8000` (`uvicorn app.main:app --reload`)
    *   Frontend en puerto `5173` (`npm run dev`)
2.  Configura tu túnel en un bloque de notas o en tu archivo `ngrok.yml`:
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
3.  Inicia ngrok:
    ```bash
    ngrok start --all
    ```
4.  Copia la URL segura `https://...` generada para el túnel `backend` y configúrala como `VITE_API_URL` en tu archivo `.env` del frontend **antes** de hacer el `npm run build` y `npx cap sync`.