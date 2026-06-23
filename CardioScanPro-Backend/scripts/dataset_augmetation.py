# dataset_augmentation.py
from pathlib import Path
import shutil, csv, random, math
import cv2
import numpy as np
import albumentations as A

# ======================
# Parámetros
# ======================
SEED = 42
TARGET_PER_CLASS = 500              # objetivo por clase en train
COPY_FIRST_RATIO = 0.5              # fracción del déficit que se cubre con duplicación
IMG_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}

PROJECT_ROOT = Path(r"C:\Users\belen\OneDrive\Escritorio\ECG-MOBILENETV4")
TRAIN_ROOT   = PROJECT_ROOT / "dataset_split" / "train"     # entrada/salida
VAL_ROOT     = PROJECT_ROOT / "dataset_split" / "val"       # no se toca
LOG_ROOT     = PROJECT_ROOT / "_logs"

LOG_ROOT.mkdir(parents=True, exist_ok=True)

random.seed(SEED)
np.random.seed(SEED)

# ======================
# Augmentations (realistas)
# ======================
def build_aug():
    return A.Compose([
        A.Rotate(limit=7, border_mode=cv2.BORDER_REPLICATE, p=0.7),
        A.Perspective(scale=(0.02, 0.05), keep_size=True, p=0.5),
        A.ShiftScaleRotate(shift_limit=0.02, scale_limit=0.03, rotate_limit=0, border_mode=cv2.BORDER_REPLICATE, p=0.5),

        A.GridDistortion(num_steps=5, distort_limit=0.05, border_mode=cv2.BORDER_REPLICATE, p=0.35),
        # A.ElasticTransform(alpha=20, sigma=5, alpha_affine=5, border_mode=cv2.BORDER_REPLICATE, p=0.2),

        A.RandomBrightnessContrast(brightness_limit=0.15, contrast_limit=0.15, p=0.7),
        A.RandomShadow(num_shadows_lower=1, num_shadows_upper=2, shadow_dimension=5, p=0.35),

        A.MotionBlur(blur_limit=3, p=0.25),
        A.GaussNoise(var_limit=(5.0, 20.0), p=0.35),
        A.ImageCompression(quality_lower=60, quality_upper=95, p=0.5),

        A.RGBShift(r_shift_limit=5, g_shift_limit=5, b_shift_limit=5, p=0.2),
        A.CLAHE(clip_limit=2.0, tile_grid_size=(8,8), p=0.15),
    ])

AUG = build_aug()

def list_images(folder: Path):
    return [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS]

def safe_write(img: np.ndarray, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower()
    params = [cv2.IMWRITE_JPEG_QUALITY, 95] if ext in [".jpg",".jpeg"] else []
    cv2.imwrite(str(path), img, params)

def read_image(path: Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"No se pudo leer: {path}")
    return img

def augment_image(img: np.ndarray) -> np.ndarray:
    if len(img.shape) == 2:
        rgb = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    else:
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    out = AUG(image=rgb)["image"]
    return cv2.cvtColor(out, cv2.COLOR_RGB2BGR)

classes = [d for d in TRAIN_ROOT.iterdir() if d.is_dir()]
if not classes:
    raise SystemExit(f"No hay clases en {TRAIN_ROOT}")

dup_manifest = LOG_ROOT / "balance_duplications.csv"
aug_manifest = LOG_ROOT / "balance_augmentations.csv"
summary_path = LOG_ROOT / "balance_summary.csv"

dup_rows, aug_rows, summary_rows = [], [], []

for cls_dir in sorted(classes, key=lambda p: p.name):
    cls_name = cls_dir.name
    images = list_images(cls_dir)
    n_now = len(images)

    if n_now == 0:
        print(f"[AVISO] '{cls_name}' sin imágenes. Se omite.")
        summary_rows.append({"class": cls_name, "before": 0, "copied": 0, "augmented": 0, "after": 0})
        continue

    if n_now >= TARGET_PER_CLASS:
        print(f"[OK] '{cls_name}': {n_now} >= {TARGET_PER_CLASS}. Sin cambios.")
        summary_rows.append({"class": cls_name, "before": n_now, "copied": 0, "augmented": 0, "after": n_now})
        continue

    deficit = TARGET_PER_CLASS - n_now
    to_copy = int(deficit * COPY_FIRST_RATIO)
    to_aug  = deficit - to_copy

    # ---- Duplicación
    pool = images.copy()
    random.shuffle(pool)
    copied = 0
    idx = 0
    while copied < to_copy:
        src = pool[idx % len(pool)]
        dst = cls_dir / f"{src.stem}__copy{copied+1}{src.suffix}"
        i = 1
        while dst.exists():
            dst = cls_dir / f"{src.stem}__copy{copied+1}_{i}{src.suffix}"
            i += 1
        shutil.copy2(src, dst)
        dup_rows.append({"class": cls_name, "src": str(src), "dst": str(dst)})
        images.append(dst)
        copied += 1
        idx += 1

    # ---- Augmentación
    base_pool = images.copy()
    random.shuffle(base_pool)
    augmented = 0
    idx = 0
    while augmented < to_aug:
        src = base_pool[idx % len(base_pool)]
        try:
            img = read_image(src)
            aug_img = augment_image(img)
            dst = cls_dir / f"{src.stem}__aug{augmented+1}.jpg"
            i = 1
            while dst.exists():
                dst = cls_dir / f"{src.stem}__aug{augmented+1}_{i}.jpg"
                i += 1
            safe_write(aug_img, dst)
            aug_rows.append({"class": cls_name, "src": str(src), "dst": str(dst)})
            images.append(dst)
            augmented += 1
            idx += 1
        except Exception as e:
            print(f"[WARN] Augment falló con '{src.name}': {e}")
            idx += 1
            if idx > len(base_pool) * 3:
                break

    after = len(images)
    print(f"[BALANCE] {cls_name}: antes={n_now} | copias={to_copy} | aug={to_aug} | final={after}")
    summary_rows.append({"class": cls_name, "before": n_now, "copied": to_copy, "augmented": to_aug, "after": after})

# ---- Guardar logs
with open(dup_manifest, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["class","src","dst"])
    w.writeheader()
    w.writerows(dup_rows)

with open(aug_manifest, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["class","src","dst"])
    w.writeheader()
    w.writerows(aug_rows)

with open(summary_path, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["class","before","copied","augmented","after"])
    w.writeheader()
    w.writerows(summary_rows)

print("\nListo ✅")
print(f"Resumen: {summary_path}")
print(f"Copias : {dup_manifest}")
print(f"Augment: {aug_manifest}")
