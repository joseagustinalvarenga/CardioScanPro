import os
import sys
import base64
import random
import requests
import pathlib
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import classification_report, confusion_matrix
from collections import Counter

# =============================================================================
# CONFIGURACIÓN
# =============================================================================
# URL de tu API local (Asegúrate de que uvicorn esté corriendo)
API_URL = "http://localhost:8000/api/predict"

# Ruta del dataset REAL para probar
TEST_DATA_DIR = r"datasets\dataset_scan\train"

# Cantidad de imágenes a probar por clase (para no estar 1 hora esperando)
IMAGES_PER_CLASS = 20  

# Mapeo: Nombre de Carpeta -> Nombre que devuelve la API
# Esto es necesario para comparar Peras con Peras
FOLDER_MAP = {
    "ECG Images of Myocardial Infarction Patients (240x12=2880)": "Infarction",
    "ECG Images of Patient that have History of MI (172x12=2064)": "History_MI",
    "ECG Images of Patient that have abnormal heartbeat (233x12=2796)": "Abnormal_Heartbeat",
    "Normal Person ECG Images (284x12=3408)": "Normal"
}

# Extensiones válidas
VALID_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}

# =============================================================================
# FUNCIONES AUXILIARES
# =============================================================================
def image_to_base64(path):
    """Lee un archivo de imagen y lo convierte a string Base64."""
    with open(path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def test_api():
    root = pathlib.Path(TEST_DATA_DIR)
    if not root.exists():
        print(f"❌ Error: No existe la ruta {TEST_DATA_DIR}")
        return

    print(f"📡 Conectando a: {API_URL}")
    print(f"📂 Dataset: {TEST_DATA_DIR}")
    print("-" * 50)

    y_true = []
    y_pred = []
    total_processed = 0

    # Recorremos las carpetas mapeadas
    for folder_long_name, class_short_name in FOLDER_MAP.items():
        folder_path = root / folder_long_name
        
        # Buscar recursivamente
        files = []
        # Intentar ruta directa
        files.extend([p for p in folder_path.rglob("*") if p.suffix.lower() in VALID_EXTS])
        
        # Si no encuentra (por la estructura anidada del dataset real), buscar más profundo
        if not files:
            files.extend([p for p in (root).rglob("*") if p.suffix.lower() in VALID_EXTS and folder_long_name in str(p)])

        total_found = len(files)
        if total_found == 0:
            print(f"⚠️  Clase '{class_short_name}': No se encontraron imágenes.")
            continue

        # Seleccionar muestra aleatoria
        if total_found > IMAGES_PER_CLASS:
            random.shuffle(files)
            files = files[:IMAGES_PER_CLASS]
            print(f"   -> Clase '{class_short_name}': {total_found} imgs. Probando {len(files)} al azar.")
        else:
            print(f"   -> Clase '{class_short_name}': Probando todas ({len(files)}).")

        # Enviar cada imagen a la API
        for img_path in files:
            try:
                # 1. Convertir a B64
                b64_str = image_to_base64(img_path)
                
                # 2. Payload JSON
                payload = {"image_b64": b64_str}
                
                # 3. Request POST
                response = requests.post(API_URL, json=payload, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    pred_label = data["top_class"] # La API devuelve 'top_class'
                    
                    y_true.append(class_short_name)
                    y_pred.append(pred_label)
                    
                    # print(f"      ✅ {img_path.name} -> {pred_label} ({data['top_prob']:.2f})")
                else:
                    print(f"      ❌ Error {response.status_code}: {response.text}")

            except Exception as e:
                print(f"      ❌ Excepción con {img_path.name}: {e}")
            
            total_processed += 1

    # =============================================================================
    # RESULTADOS
    # =============================================================================
    print("\n" + "="*50)
    print(f"📊 RESULTADOS DE LA API ({total_processed} peticiones)")
    print("="*50)

    if len(y_true) > 0:
        # Reporte de texto
        print("\nClassification Report:")
        print(classification_report(y_true, y_pred, digits=4))

        # Matriz
        cm = confusion_matrix(y_true, y_pred)
        labels = sorted(list(set(y_true) | set(y_pred)))
        
        plt.figure(figsize=(8, 6))
        sns.heatmap(cm, annot=True, fmt='d', cmap='Greens', 
                    xticklabels=labels, yticklabels=labels)
        plt.title('Matriz de Confusión - API REST')
        plt.ylabel('Real')
        plt.xlabel('Predicho por API')
        plt.tight_layout()
        plt.show()
    else:
        print("No se obtuvieron resultados para graficar.")

if __name__ == "__main__":
    # Verificar conexión básica primero
    try:
        health = requests.get(API_URL.replace("/predict", "/health"))
        if health.status_code == 200:
            print("✅ API Online. Iniciando test masivo...")
            test_api()
        else:
            print(f"❌ API devolvió status {health.status_code} en /health")
    except requests.exceptions.ConnectionError:
        print("❌ No se pudo conectar a localhost:8000. ¿Está corriendo 'uvicorn'?")