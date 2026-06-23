import os
from pathlib import Path
from typing import List
import cv2
import numpy as np
from tqdm import tqdm
from sklearn.metrics import classification_report, confusion_matrix

import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import csv

# 📌 Importamos desde services (ajustá si tus paths difieren)
from app.services.inference_service import InferenceService
from app.services.preprocess import minimal_preprocess


# --- CONFIGURACIÓN ---
PROJECT_ROOT = Path(__file__).resolve().parents[2]
REAL_TEST_DIR = PROJECT_ROOT / "Dataset-real"

RESULTS_ROOT = PROJECT_ROOT / "results"
RESULTS_ROOT.mkdir(exist_ok=True)

# Subcarpeta del experimento (con timestamp)
run_name = datetime.now().strftime("real_test_run_%Y%m%d_%H%M%S")
RUN_DIR = RESULTS_ROOT / run_name
RUN_DIR.mkdir(parents=True, exist_ok=True)



def list_images_per_class(base_dir: Path):
    """ Devuelve class_names y samples (img_path, class_idx). """
    class_dirs = sorted(
        [d for d in base_dir.iterdir() if d.is_dir()],
        key=lambda p: p.name.lower()
    )

    class_names = [d.name for d in class_dirs]
    name_to_idx = {name: idx for idx, name in enumerate(class_names)}

    samples = []
    exts = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}

    for cdir in class_dirs:
        cidx = name_to_idx[cdir.name]
        for root, _, files in os.walk(cdir):
            for f in files:
                if Path(f).suffix.lower() in exts:
                    samples.append((Path(root) / f, cidx))

    return class_names, samples

def save_confusion_matrix(cm, display_names, out_path: Path):
    """ Guarda matriz de confusión como imagen legible usando etiquetas cortas. """
    plt.figure(figsize=(8, 6), dpi=300)

    import seaborn as sns
    sns.heatmap(
        cm,
        annot=True,
        fmt="d",
        cmap="Blues",
        xticklabels=display_names,
        yticklabels=display_names,
        cbar=True,
        annot_kws={"size": 10}
    )

    plt.xlabel("Predicción", fontsize=12)
    plt.ylabel("Etiqueta real", fontsize=12)
    plt.title("Matriz de Confusión - Dataset Real", fontsize=14, pad=10)

    plt.xticks(rotation=0)
    plt.yticks(rotation=0)

    plt.tight_layout()
    plt.savefig(out_path)
    plt.close()


def shorten_class_names(class_names):
    """
    Devuelve una lista de nombres cortos para usar en gráficos.
    Intenta mapear las clases del Mendeley a:
      - MI  = Infarction
      - HMI = History of MI
      - HB  = Abnormal heartbeat
      - N   = Normal
    Si no reconoce el patrón, devuelve una abreviatura genérica.
    """
    short_names = []

    for name in class_names:
        lower = name.lower()

        if "history" in lower and "infarction" in lower:
            short_names.append("PMI")      # History of MI
        elif "myocardial infarction" in lower:
            short_names.append("MI")       # Infarction agudo
        elif "abnormal heartbeat" in lower:
            short_names.append("HB")       # HeartBeat anormal
        elif "normal" in lower:
            short_names.append("N")        # Normal
        else:
            # fallback genérico: primeras letras de cada palabra
            parts = [p[0].upper() for p in name.split() if p]
            short = "".join(parts)
            short_names.append(short if short else name[:3])

    return short_names


def main():
    print(f"Usando dataset real desde: {REAL_TEST_DIR}")

    if not REAL_TEST_DIR.exists():
        raise FileNotFoundError(f"No existe la carpeta de test real: {REAL_TEST_DIR}")

    class_names, samples = list_images_per_class(REAL_TEST_DIR)

    # Nombres cortos para gráficos (MI, HMI, HB, N)
    display_names = shorten_class_names(class_names)

    # Guardar mapping para referencia en la tesis
    mapping_path = RUN_DIR / "class_name_mapping.txt"
    with open(mapping_path, "w", encoding="utf-8") as f:
        f.write("Mapping etiquetas completas -> abreviaturas usadas en los gráficos\n\n")
        for full, short in zip(class_names, display_names):
            f.write(f"{full}  -->  {short}\n")


    print("\nClases detectadas:")
    for i, cname in enumerate(class_names):
        print(f"  [{i}] {cname}")
    print(f"Total de imágenes encontradas: {len(samples)}")

    if not samples:
        print("⚠️ No se encontraron imágenes.")
        return

    svc = InferenceService()

    y_true: List[int] = []
    y_pred: List[int] = []

    # Para guardar resultados por imagen
    predictions_csv_path = RUN_DIR / "predictions.csv"
    predictions_csv = open(predictions_csv_path, "w", newline="", encoding="utf-8")
    writer = csv.writer(predictions_csv)
    writer.writerow(["filename", "true_label", "pred_label", "probs_dict"])

    for img_path, true_idx in tqdm(samples, desc="Evaluando imágenes reales"):
        img = cv2.imread(str(img_path))
        if img is None:
            print(f"⚠️ No se pudo leer la imagen: {img_path}")
            continue

        probs = svc.predict_from_img(img)
        pred_label = max(probs, key=probs.get)

        # Mapeo automático
        try:
            pred_idx = class_names.index(pred_label)
        except ValueError:
            pred_idx = np.argmax(list(probs.values()))

        y_true.append(true_idx)
        y_pred.append(pred_idx)

        writer.writerow([img_path.name, class_names[true_idx], pred_label, probs])

    predictions_csv.close()

    # --- MÉTRICAS ---
    print("\n=== RESULTADOS EN DATASET REAL (FOTOS) ===\n")

    report = classification_report(y_true, y_pred, target_names=class_names, digits=4)
    print(report)

    # Guardar reporte
    with open(RUN_DIR / "classification_report.txt", "w", encoding="utf-8") as f:
        f.write(report)

    cm = confusion_matrix(y_true, y_pred)
    print("\nMatriz de confusión:")
    print(cm)

    # Guardar CSV
    np.savetxt(RUN_DIR / "confusion_matrix.csv", cm, fmt="%d", delimiter=";")

    # Guardar heatmap como imagen
    save_confusion_matrix(cm, display_names, RUN_DIR / "confusion_matrix.png")

    print(f"\n📌 Resultados guardados en: {RUN_DIR}")
    print("   - confusion_matrix.png")
    print("   - confusion_matrix.csv")
    print("   - classification_report.txt")
    print("   - predictions.csv")
    print("\n✔️ Listo para usar en análisis y tesis.")


if __name__ == "__main__":
    main()
