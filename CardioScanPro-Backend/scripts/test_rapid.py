import os
import json
import cv2
import random
import numpy as np
import onnxruntime as ort
from pathlib import Path
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns

# ============================================================
# 1. CONFIGURACIÓN (Rutas Actualizadas)
# ============================================================
# Usamos r"..." (raw string) para que Python no confunda las barras \
MODEL_DIR = r"app\domain\models\c6"
ONNX_PATH = os.path.join(MODEL_DIR, "best_model_mixto_real.onnx")
LABELS_PATH = os.path.join(MODEL_DIR, "labels.json")

# Directorio de DATOS para probar
TEST_DATA_DIR = r"datasets\Dataset_real_scann"

# Configuración de prueba
IMAGES_PER_CLASS = 80  # Límite de imágenes aleatorias por clase
IMG_SIZE = 224

# Constantes de Normalización (ImageNet)
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD  = np.array([0.229, 0.224, 0.225], dtype=np.float32)

# Mapeo para visualización limpia
PRETTY_NAMES = {
    'ECG Images of Myocardial Infarction Patients (240x12=2880)': 'Infarction',
    'ECG Images of Patient that have History of MI (172x12=2064)': 'History_MI',
    'ECG Images of Patient that have abnormal heartbeat (233x12=2796)': 'Abnormal_Heartbeat',
    'Normal Person ECG Images (284x12=3408)': 'Normal'
}

# ============================================================
# 2. PREPROCESAMIENTO (Igual al entrenamiento)
# ============================================================
def preprocess_image(path):
    # Leer imagen
    img = cv2.imread(str(path))
    if img is None: return None
    
    # Convertir a RGB
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    # Resize (BILINEAL es importante)
    img = cv2.resize(img, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_LINEAR)
    
    # Normalización matemática
    img = img.astype(np.float32) / 255.0
    img = (img - IMAGENET_MEAN) / IMAGENET_STD
    
    # Transponer a (Channels, Height, Width) y añadir batch dim
    img = np.transpose(img, (2, 0, 1))
    img = np.expand_dims(img, 0)
    
    return img

# ============================================================
# 3. CARGA DEL MODELO Y LABELS
# ============================================================
print(f"📂 Cargando labels desde: {LABELS_PATH}")
if not os.path.exists(LABELS_PATH):
    raise FileNotFoundError(f"No se encontró el archivo: {LABELS_PATH}")

with open(LABELS_PATH, "r") as f:
    class_to_idx = json.load(f)
    # Crear mapeo inverso: índice -> nombre carpeta
    idx_to_class = {v: k for k, v in class_to_idx.items()}

print(f"🧠 Cargando modelo ONNX desde: {ONNX_PATH}")
if not os.path.exists(ONNX_PATH):
    raise FileNotFoundError(f"No se encontró el modelo: {ONNX_PATH}")

# Cargar sesión ONNX (CPU)
ort_session = ort.InferenceSession(ONNX_PATH, providers=["CPUExecutionProvider"])
input_name = ort_session.get_inputs()[0].name
output_name = ort_session.get_outputs()[0].name

# ============================================================
# 4. EJECUCIÓN DEL TEST
# ============================================================
print(f"\n🚀 Iniciando prueba ({IMAGES_PER_CLASS} imágenes aleatorias por clase)...")

y_true = []
y_pred = []
total_processed = 0

# Iterar por cada clase definida en el JSON
for class_folder_name in class_to_idx.keys():
    # Buscar carpeta correspondiente en el dataset de test
    # Usamos rglob para buscar la carpeta recursivamente por si la estructura varía
    found_folders = list(Path(TEST_DATA_DIR).rglob(class_folder_name))
    
    files = []
    if found_folders:
        # Si encuentra la carpeta, busca imágenes dentro
        for folder in found_folders:
            if folder.is_dir():
                files.extend(list(folder.glob("*.jpg")) + list(folder.glob("*.png")) + list(folder.glob("*.jpeg")))
    
    pretty_name = PRETTY_NAMES.get(class_folder_name, class_folder_name)
    total_found = len(files)
    
    if total_found == 0:
        print(f"⚠️  Clase '{pretty_name}': No se encontraron imágenes en {TEST_DATA_DIR}")
        continue

    # --- LÓGICA DE LIMITAR Y MEZCLAR ---
    if total_found > IMAGES_PER_CLASS:
        random.shuffle(files) # Aleatorizar
        files = files[:IMAGES_PER_CLASS] # Recortar
        print(f"   -> Clase '{pretty_name}': Encontrados {total_found}. Usando {len(files)} aleatorias.")
    else:
        print(f"   -> Clase '{pretty_name}': Encontrados {total_found}. Usando todas.")
    
    # Procesar las imágenes seleccionadas
    for file_path in files:
        img_tensor = preprocess_image(file_path)
        if img_tensor is None: 
            print(f"      Error leyendo: {file_path.name}")
            continue
        
        # Inferencia
        logits = ort_session.run([output_name], {input_name: img_tensor})[0]
        pred_idx = np.argmax(logits)
        
        # Guardar nombres bonitos para el reporte
        true_label_long = class_folder_name
        pred_label_long = idx_to_class[pred_idx]
        
        y_true.append(PRETTY_NAMES.get(true_label_long, true_label_long))
        y_pred.append(PRETTY_NAMES.get(pred_label_long, pred_label_long))
        
        total_processed += 1

# ============================================================
# 5. REPORTE FINAL
# ============================================================
print("\n" + "="*50)
print(f"📊 RESULTADOS DEL TEST ({total_processed} imágenes analizadas)")
print("="*50)

if len(y_true) > 0:
    # Reporte de texto
    print("\nClassification Report:")
    print(classification_report(y_true, y_pred, digits=4))

    # Matriz de Confusión Gráfica
    cm = confusion_matrix(y_true, y_pred)
    labels_present = sorted(list(set(y_true) | set(y_pred)))
    
    plt.figure(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                xticklabels=labels_present, yticklabels=labels_present)
    plt.title(f'Matriz de Confusión ONNX (Muestra: {IMAGES_PER_CLASS}/clase)')
    plt.ylabel('Real')
    plt.xlabel('Predicho')
    plt.tight_layout()
    plt.show()
else:
    print("❌ No se pudieron generar métricas (lista vacía). Revisa las rutas.")