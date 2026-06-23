from pathlib import Path
import cv2
import numpy as np

PROJECT_ROOT = Path(r"C:\Users\belen\OneDrive\Escritorio\ECG-MOBILENETV4")
INPUT_ROOT = PROJECT_ROOT / "Dataset-real"
OUTPUT_ROOT = PROJECT_ROOT / "Dataset-real-clean"
OUTPUT_ROOT.mkdir(exist_ok=True)

def mlkit_style_scan(img):
    """Simula el estilo de escaneo de ML Kit (NO threshold duro)."""

    # 1) Convertir a LAB para separar iluminación (L)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L, A, B = cv2.split(lab)

    # 2) Suavizado leve de iluminación (imitando shadow removal)
    blur = cv2.GaussianBlur(L, (51, 51), 0)
    norm_L = cv2.divide(L, blur, scale=180)

    # 3) Ligerísimo sharpen para recuperar líneas
    kernel = np.array([[0, -1, 0],
                       [-1, 5, -1],
                       [0, -1, 0]])
    sharp = cv2.filter2D(norm_L, -1, kernel)

    # 4) Reconstruir imagen LAB con nueva L
    final_lab = cv2.merge([sharp, A, B])
    clean = cv2.cvtColor(final_lab, cv2.COLOR_LAB2BGR)

    # 5) Convertir a blanco y negro suave (no threshold)
    gray = cv2.cvtColor(clean, cv2.COLOR_BGR2GRAY)
    clean_bw = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)

    return clean_bw


for cls in INPUT_ROOT.iterdir():
    if not cls.is_dir():
        continue

    outdir = OUTPUT_ROOT / cls.name
    outdir.mkdir(exist_ok=True)

    for f in cls.iterdir():
        img = cv2.imread(str(f))
        if img is None:
            continue

        processed = mlkit_style_scan(img)
        cv2.imwrite(str(outdir / f.name), processed)

print("✔ Dataset procesado con estilo MLKit real")
print("→", OUTPUT_ROOT)
