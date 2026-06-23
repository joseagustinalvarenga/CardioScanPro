import base64
import requests
import sys
import pathlib
from collections import Counter
import numpy as np
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, classification_report

# =============================================================================
# CONFIGURACIÓN
# =============================================================================
API_URL = "http://localhost:8000/api/predict"

# Extensiones de imagen válidas
IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".heic", ".tif", ".tiff"}

# Mapeo de carpetas -> clases reales (nombres cortos que devuelve la API)
FOLDER_TO_CLASS = {
    "ECG Images of Myocardial Infarction Patients (240x12=2880)": "Infarction",
    "ECG Images of Patient that have abnormal heartbeat (233x12=2796)": "Abnormal_Heartbeat",
    "ECG Images of Patient that have History of MI (172x12=2064)": "History_MI",
    "Normal Person ECG Images (284x12=3408)": "Normal",
}

# =============================================================================
# FUNCIONES
# =============================================================================
def img_to_b64(path: pathlib.Path) -> str:
    """Lee archivo binario y retorna string Base64."""
    try:
        raw = path.read_bytes()
        return base64.b64encode(raw).decode("utf-8")
    except Exception as e:
        print(f"Error leyendo archivo {path}: {e}")
        return None

def get_predicted_class(response_json: dict) -> str:
    """Extrae la clase predicha del JSON de respuesta."""
    try:
        return response_json["top_class"]
    except KeyError:
        raise ValueError(f"No se encontró 'top_class' en la respuesta: {response_json}")

import random

# ... (imports)

def iter_images(root_dir: pathlib.Path, samples_per_class: int = None):
    """
    Recorre recursivamente el directorio raíz.
    Devuelve generador de tuplas: (path_imagen, nombre_clase_real)
    Si samples_per_class está definido, toma esa cantidad aleatoria por clase.
    """
    for folder_long_name, class_short_name in FOLDER_TO_CLASS.items():
        # Opción 1: La carpeta está directamente en root_dir
        target_dir = root_dir / folder_long_name
        
        # Opción 2: Buscar recursivamente si no está directo
        if not target_dir.exists():
            candidates = list(root_dir.rglob(folder_long_name))
            if candidates:
                target_dir = candidates[0]
        
        if not target_dir.exists() or not target_dir.is_dir():
            print(f"⚠ Advertencia: No se encontró la carpeta '{folder_long_name}'")
            continue
            
        print(f"📂 Escaneando carpeta: {folder_long_name} -> Clase: {class_short_name}")
        
        # Recolectar todas las imágenes válidas
        all_class_images = []
        for img_path in target_dir.rglob("*"):
            if img_path.is_file() and img_path.suffix.lower() in IMG_EXTS:
                all_class_images.append(img_path)

        total_found = len(all_class_images)
        
        # Muestreo aleatorio si se solicita
        if samples_per_class is not None:
            if total_found > samples_per_class:
                random.shuffle(all_class_images)
                all_class_images = all_class_images[:samples_per_class]
                print(f"   └── Seleccionadas {len(all_class_images)} imágenes aleatorias (de {total_found})")
            else:
                print(f"   └── Se usarán todas las {total_found} imágenes encontradas (menor al límite {samples_per_class})")
        else:
            print(f"   └── Encontradas {total_found} imágenes.")

        # Yield
        for img_path in all_class_images:
            yield img_path, class_short_name

def plot_confusion_matrix_blue(cm, labels, output_file="confusion_matrix_api.png"):
    """
    Dibuja y guarda la matriz de confusión usando escala de AZULES.
    """
    fig, ax = plt.subplots(figsize=(8, 8))
    
    # cmap=plt.cm.Blues hace que sea monocromático azul
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    
    ax.set_title("Matriz de Confusión - Validación API")
    plt.colorbar(im, ax=ax)

    # Configurar ejes
    ax.set_xticks(np.arange(len(labels)))
    ax.set_yticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_yticklabels(labels)

    # Poner los números dentro de los cuadros con contraste inteligente
    # Si el cuadro es muy oscuro (azul fuerte), el texto es blanco.
    # Si es claro, el texto es negro.
    thresh = cm.max() / 2.0 if cm.max() > 0 else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j,
                i,
                format(cm[i, j], 'd'),
                ha="center",
                va="center",
                fontsize=10,
                color="white" if cm[i, j] > thresh else "black",
            )

    plt.tight_layout()
    plt.savefig(output_file, dpi=150)
    print(f"\n📊 Imagen guardada: {output_file}")
    plt.close()

# =============================================================================
# MAIN
# =============================================================================
def main():
    if len(sys.argv) < 2:
        print("Uso: python test_dataset_api.py <ruta_del_dataset>")
        print("Ej:  python test_dataset_api.py datasets/Dataset_real_scann")
        sys.exit(1)

    root_dir = pathlib.Path(sys.argv[1])
    if not root_dir.exists():
        print(f"❌ La ruta {root_dir} no existe.")
        sys.exit(1)

    if root_dir.is_file():
        print(f"⚠️  Parece que estás intentando probar una sola imagen.")
        print(f"👉 Este script es para datasets completos y requiere conexión a API.")
        print(f"👉 Para una sola imagen (offline), usa el otro script:")
        print(f"   python scripts/test_single.py \"{sys.argv[1]}\"")
        sys.exit(1)

    # Verificar conexión API
    try:
        requests.get(API_URL.replace("/predict", "/health"), timeout=2)
        print("✅ API Online. Comenzando test masivo...")
    except Exception:
        print(f"❌ No se pudo conectar a {API_URL}. Asegúrate de que 'uvicorn' esté corriendo.")
        sys.exit(1)

    # Usar 50 muestras por clase (total 200 imágenes)
    all_files = list(iter_images(root_dir, samples_per_class=50))
    total_imgs = len(all_files)
    
    if total_imgs == 0:
        print("❌ No se encontraron imágenes válidas.")
        sys.exit(1)

    print(f"\n🚀 Iniciando procesamiento de {total_imgs} imágenes...\n")

    y_true = []
    y_pred = []
    errors = 0

    for idx, (img_path, true_class) in enumerate(all_files, start=1):
        if idx % 10 == 0 or idx == total_imgs:
            print(f"[{idx}/{total_imgs}] Procesando...", end='\r')

        b64 = img_to_b64(img_path)
        if not b64:
            errors += 1
            continue

        try:
            payload = {"image_b64": b64}
            # Timeout de 30s por seguridad
            r = requests.post(API_URL, json=payload, timeout=30) 

            if r.status_code == 200:
                resp_json = r.json()
                pred_class = get_predicted_class(resp_json)
                
                y_true.append(true_class)
                y_pred.append(pred_class)
            else:
                print(f"\n❌ API Error {r.status_code} en {img_path.name}: {r.text}")
                errors += 1

        except Exception as e:
            print(f"\n❌ Excepción en {img_path.name}: {e}")
            errors += 1

    print(f"\n\n✅ Procesamiento finalizado. Errores: {errors}")

    if not y_true:
        print("No hay resultados suficientes.")
        sys.exit(0)

    # Reportes
    print("\n=== Conteo de clases reales ===")
    print(Counter(y_true))

    print("\n=== Conteo de clases predichas ===")
    print(Counter(y_pred))

    labels = sorted(list(set(y_true) | set(y_pred)))
    
    print("\n=== Classification Report ===")
    print(classification_report(y_true, y_pred, digits=4))

    # Generar Matriz
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    print("\n=== Matriz de Confusión (Texto) ===")
    print(cm)
    
    # Graficar con estilo AZUL
    plot_confusion_matrix_blue(cm, labels)

if __name__ == "__main__":
    main()

# python scripts/test_dataset.py "datasets/dataset_real_scann" 