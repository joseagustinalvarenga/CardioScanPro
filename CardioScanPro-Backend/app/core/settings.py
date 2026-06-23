import os

# 1. Definir la raíz del proyecto para rutas absolutas robustas
# Asume que este archivo está en: app/core/settings.py
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 2. Rutas del Modelo
# Usamos os.path.join para compatibilidad Windows/Linux
DEFAULT_MODEL_PATH = os.path.join(BASE_DIR, "app", "domain", "models", "c8", "best_finetuned.onnx") #modelo nuevo 
DEFAULT_LABELS_PATH = os.path.join(BASE_DIR, "app", "domain", "models", "c8", "labels.json")

MODEL_PATH = os.getenv("MODEL_PATH", DEFAULT_MODEL_PATH)
LABELS_PATH = os.getenv("LABELS_PATH", DEFAULT_LABELS_PATH)

# 3. Debug: mostrar rutas calculadas
print(f"🔍 BASE_DIR: {BASE_DIR}")
print(f"🔍 MODEL_PATH: {MODEL_PATH}")
print(f"🔍 Model exists: {os.path.exists(MODEL_PATH)}")
print(f"🔍 LABELS_PATH: {LABELS_PATH}")
print(f"🔍 Labels exist: {os.path.exists(LABELS_PATH)}")

# 3. Constantes Matemáticas (ImageNet)
# Exactamente las mismas que usamos en el entrenamiento y el test exitoso
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD  = [0.229, 0.224, 0.225]
IMG_SIZE = 224

# 4. Configuración de API / Seguridad
MAX_IMAGE_B64_BYTES = int(os.getenv("MAX_IMAGE_B64_BYTES", 2_500_000))
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*")

# 5. Debugging / Auditoría
SAVE_RECEIVED_IMAGES = os.getenv("SAVE_RECEIVED_IMAGES", "false").lower() == "true"
RECEIVED_DIR = os.path.join(BASE_DIR, os.getenv("RECEIVED_DIR", os.path.join("results", "received")))

# 6. Mapeo de Clases (Nombres largos -> Nombres cortos)
CLASS_NAME_MAPPING = {
    "ECG Images of Myocardial Infarction Patients (240x12=2880)": "Infarction",
    "ECG Images of Patient that have History of MI (172x12=2064)": "History_MI",
    "ECG Images of Patient that have abnormal heartbeat (233x12=2796)": "Abnormal_Heartbeat",
    "Normal Person ECG Images (284x12=3408)": "Normal"
}