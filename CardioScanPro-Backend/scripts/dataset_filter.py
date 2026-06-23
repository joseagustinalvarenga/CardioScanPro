# dataset_filter.py
from pathlib import Path
from random import Random
import shutil, csv
from math import floor

# ======================
# Parámetros
# ======================
SEED = 42
VAL_RATIO = 0.20                     # 20% validación
REALTEST_PER_CLASS = 40              # imágenes por clase reservadas para impresión/foto (Real-Test)
MOVE_FILES = True                    # True = mover; False = copiar
IMG_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}

# Raíz del dataset original (carpetas por clase)
PROJECT_ROOT  = Path(r"C:\Users\belen\OneDrive\Escritorio\ECG-MOBILENETV4")
DATASET_ROOT  = PROJECT_ROOT / "dataset"

# Salidas
SPLIT_ROOT    = PROJECT_ROOT / "dataset_split"
TRAIN_ROOT    = SPLIT_ROOT / "train"
VAL_ROOT      = SPLIT_ROOT / "val"

REAL_ROOT     = PROJECT_ROOT / "dataset_real"
REAL_SOURCE   = REAL_ROOT / "source"   # lo que vas a imprimir (no entrenan)
LOG_ROOT      = PROJECT_ROOT / "_logs"

for p in [TRAIN_ROOT, VAL_ROOT, REAL_SOURCE, LOG_ROOT]:
    p.mkdir(parents=True, exist_ok=True)

rng = Random(SEED)

def list_imgs(folder: Path):
    return [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMG_EXTS]

def move_or_copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        stem, suf = dst.stem, dst.suffix
        i = 1
        while (dst.parent / f"{stem}__dup{i}{suf}").exists():
            i += 1
        dst = dst.parent / f"{stem}__dup{i}{suf}"
    if MOVE_FILES:
        shutil.move(str(src), str(dst))
    else:
        shutil.copy2(str(src), str(dst))
    return dst

classes = [d.name for d in DATASET_ROOT.iterdir() if d.is_dir()]
if not classes:
    raise SystemExit(f"No se encontraron clases dentro de: {DATASET_ROOT}")

manifest_rows = []
summary_rows  = []

print("\n=== FILTRO INICIAL: Holdout Real-Test + Split 80/20 Estratificado ===\n")
print(f"{'Clase':40} {'Total':>6} {'RealT':>6} {'Train':>6} {'Val':>6}")
print("-"*70)

for cls in sorted(classes):
    src_cls_dir = DATASET_ROOT / cls
    files = list_imgs(src_cls_dir)
    n_total = len(files)
    if n_total == 0:
        print(f"[AVISO] Clase '{cls}' sin imágenes. Se omite.")
        continue

    # Barajar para reproducibilidad
    files = sorted(files)            # orden estable + semilla
    rng.shuffle(files)

    # 1) Holdout para Real-Test (capado si la clase es chica)
    n_real = min(REALTEST_PER_CLASS, max(0, n_total - 2))  # deja al menos 2 imgs para split
    real_subset = set(files[:n_real])
    remain = [p for p in files if p not in real_subset]

    # Mover/copiar a dataset_real/source/<clase>
    for f in real_subset:
        newp = move_or_copy(f, REAL_SOURCE / cls / f.name)
        manifest_rows.append({"class": cls, "split": "real_source", "orig_path": str(f), "new_path": str(newp)})

    # 2) Split 80/20 con el resto
    n_remain = len(remain)
    if n_remain == 0:
        print(f"[WARN] '{cls}' quedó sin imágenes tras reservar Real-Test. Revisa REALTEST_PER_CLASS.")
        summary_rows.append({"class": cls, "total": n_total, "realtest": n_real, "train": 0, "val": 0})
        continue

    n_val = max(1, floor(n_remain * VAL_RATIO)) if n_remain > 1 else 1
    val_set = set(remain[:n_val])
    train_set = [p for p in remain if p not in val_set]

    # Crear carpetas destino
    (TRAIN_ROOT / cls).mkdir(parents=True, exist_ok=True)
    (VAL_ROOT / cls).mkdir(parents=True, exist_ok=True)

    # Mover/copiar train
    for f in train_set:
        newp = move_or_copy(f, TRAIN_ROOT / cls / f.name)
        manifest_rows.append({"class": cls, "split": "train", "orig_path": str(f), "new_path": str(newp)})
    # Mover/copiar val
    for f in val_set:
        newp = move_or_copy(f, VAL_ROOT / cls / f.name)
        manifest_rows.append({"class": cls, "split": "val", "orig_path": str(f), "new_path": str(newp)})

    print(f"{cls:40} {n_total:6d} {n_real:6d} {len(train_set):6d} {len(val_set):6d}")
    summary_rows.append({
        "class": cls,
        "total": n_total,
        "realtest": n_real,
        "train": len(train_set),
        "val": len(val_set)
    })

# === Guardar logs ===
manifest_path = LOG_ROOT / "filter_manifest.csv"
summary_path  = LOG_ROOT / "filter_summary.csv"

with open(manifest_path, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["class","split","orig_path","new_path"])
    w.writeheader()
    w.writerows(manifest_rows)

with open(summary_path, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["class","total","realtest","train","val"])
    w.writeheader()
    w.writerows(summary_rows)

print("\nListo")
print(f"Resumen:  {summary_path}")
print(f"Manifest: {manifest_path}")
print(f"Estructura creada en: {SPLIT_ROOT} y {REAL_SOURCE}")
