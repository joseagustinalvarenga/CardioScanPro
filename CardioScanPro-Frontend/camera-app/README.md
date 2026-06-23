# CardioScanPro - Camera Application 📸

Este es el subdirectorio de desarrollo que contiene el código fuente de la aplicación móvil híbrida React + TypeScript de **CardioScanPro**.

---

## 🛠️ Comandos de Desarrollo

Dentro de esta carpeta (`camera-app/`), puedes ejecutar:

*   `npm install` - Instala las dependencias necesarias.
*   `npm run dev` - Levanta el servidor de desarrollo local con Vite en `http://localhost:5173`.
*   `npm run dev -- --host 0.0.0.0 --port 5173` - Levanta el servidor exponiéndolo a la red local (para probar desde el celular).
*   `npm run build` - Compila la aplicación en la carpeta `dist/`.
*   `npx cap sync` - Sincroniza la build web con el proyecto nativo Android.
*   `npx cap open android` - Abre el módulo de Android en Android Studio.

---

## 🔧 Configuración Rápida de Conexión

Asegúrate de configurar tu archivo `.env` en este directorio:
```ini
VITE_API_URL=http://localhost:8000
```

> [!NOTE]
> Para leer la guía detallada sobre cómo configurar el túnel con **ngrok** y cómo compilar el archivo APK para Android, por favor consulta el **[README principal del Frontend](file:///c:/Users/usuario/Desktop/CardioScanPro/CardioScanPro-Frontend/README.md)**.
