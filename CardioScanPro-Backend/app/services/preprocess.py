import base64
import re
import cv2
import numpy as np
from app.core.settings import IMG_SIZE, IMAGENET_MEAN, IMAGENET_STD

def decode_b64_image(b64_string: str) -> np.ndarray:
    """Decodifica Base64 a imagen OpenCV (numpy)."""
    if b64_string.startswith("data:"):
        try:
            _, b64_data = b64_string.split(",", 1)
        except ValueError:
            raise ValueError("Formato de data URL inválido")
    else:
        b64_data = b64_string

    b64_data = re.sub(r"\s+", "", b64_data)
    missing_padding = len(b64_data) % 4
    if missing_padding:
        b64_data += "=" * (4 - missing_padding)

    try:
        raw = base64.b64decode(b64_data)
        arr = np.frombuffer(raw, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("No se pudo decodificar la imagen base64")
        return img
    except Exception as e:
        raise ValueError(f"Error al decodificar base64: {str(e)}")

def ensure_rgb(img: np.ndarray) -> np.ndarray:
    """Convierte BGR/BGRA/GRAY a RGB."""
    if img.ndim == 2:
        return cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
    elif img.ndim == 3:
        channels = img.shape[2]
        if channels == 1:
            return cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        elif channels == 3:
            return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        elif channels == 4:
            return cv2.cvtColor(img, cv2.COLOR_BGRA2RGB)
    raise ValueError(f"Formato no soportado: {img.shape}")

def minimal_preprocess(img: np.ndarray, target: int = IMG_SIZE) -> np.ndarray:
    """
    Preprocesamiento alineado 100% con el entrenamiento:
      1. RGB
      2. Grayscale -> 3 canales identicos (R=G=B), igual que convert("L") + Grayscale(3)
      3. Resize directo sin padding
    """
    # 1. Asegurar RGB
    rgb = ensure_rgb(img)

    # 2. Convertir a grayscale y replicar a 3 canales (igual que entrenamiento)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    rgb = cv2.merge([gray, gray, gray])

    # 3. Resize DIRECTO (Squashing) - Igual que en el entrenamiento
    resized = cv2.resize(rgb, (target, target), interpolation=cv2.INTER_LINEAR)

    return resized

def to_tensor_nchw_norm(rgb: np.ndarray) -> np.ndarray:
    mean = np.array(IMAGENET_MEAN, dtype=np.float32)
    std  = np.array(IMAGENET_STD,  dtype=np.float32)

    x = rgb.astype(np.float32) / 255.0
    x = (x - mean) / std
    x = np.transpose(x, (2, 0, 1))
    x = np.expand_dims(x, 0)
    return x.astype(np.float32)
