import os
import requests
import base64
import json
from pathlib import Path

# Configuración
API_URL = "http://127.0.0.1:8000/api/analyze"
DATASET_ROOT = r"C:\Users\usuario\Documents\TESIS PROYECTOS\ECG-MOBILENETV4\datasets\dataset_real\source"

def get_first_image_files(root, limit=2):
    """Encuentra las primeras 'limit' imágenes recursivamente."""
    files = []
    for dirpath, _, filenames in os.walk(root):
        for f in filenames:
            if f.lower().endswith(('.png', '.jpg', '.jpeg')):
                files.append(os.path.join(dirpath, f))
                if len(files) >= limit:
                    return files
    return files

def test_analyze():
    images = get_first_image_files(DATASET_ROOT, limit=2)
    
    if not images:
        print("No se encontraron imágenes en el dataset source.")
        return

    print(f"Probando con {len(images)} imágenes...")
    
    for img_path in images:
        filename = os.path.basename(img_path)
        print(f"\nProcesando: {filename}")
        
        # Codificar imagen
        with open(img_path, "rb") as f:
            b64_string = base64.b64encode(f.read()).decode("utf-8")
            
        payload = {
            "image": b64_string,
            "clinical": {
                "name": filename,  # Enviamos el nombre del archivo como nombre de paciente
                "age": 30,
                "sintomaPrincipal": "Test Auto",
                "inicio": "1h",
                "desencadenante": "Esfuerzo",
                "medicacion": "no",
                "antecedentes": {"Diabetes": False},
                "otrasCond": {}
            }
        }
        
        try:
            resp = requests.post(API_URL, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                print(f"✅ Respuesta OK. API Pred: {data['top_class']}")
            else:
                print(f"❌ Error API {resp.status_code}: {resp.text}")
                
        except Exception as e:
            print(f"Error de conexión: {e}")

if __name__ == "__main__":
    test_analyze()
