import json
import os
import numpy as np
import onnxruntime as ort
from typing import Dict, List

from app.core.settings import MODEL_PATH, LABELS_PATH, CLASS_NAME_MAPPING
from app.services.preprocess import minimal_preprocess, to_tensor_nchw_norm

class InferenceService:
    """
    Encapsula:
      - Carga única del modelo ONNX (Singleton pattern implícito).
      - Preprocesamiento y normalización.
      - Inferencia y cálculo de probabilidades.
    """
    def __init__(self):
        # 1. Cargar etiquetas
        self.labels = self._load_labels(LABELS_PATH)
        print(f"📂 Labels cargados ({len(self.labels)} clases): {self.labels}")

        # 2. Verificar modelo
        print(f"🧠 Cargando modelo ONNX desde: {MODEL_PATH}")
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"❌ No se encontró el modelo en: {MODEL_PATH}\n"
                                    f"   Directorio actual: {os.getcwd()}\n"
                                    f"   Files en ese directorio: {os.listdir(os.path.dirname(MODEL_PATH)) if os.path.exists(os.path.dirname(MODEL_PATH)) else 'DIRECTORIO NO EXISTE'}")

        # 3. Cargar sesión de inferencia (CPU)
        # Esto es lo pesado, por eso se hace solo una vez en el __init__
        try:
            self.session = ort.InferenceSession(MODEL_PATH, providers=["CPUExecutionProvider"])
        except Exception as ort_error:
            print(f"❌ Error cargando modelo ONNX con onnxruntime: {ort_error}")
            raise
        
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        print("✅ Modelo ONNX cargado exitosamente en memoria.")

    def _load_labels(self, path: str) -> List[str]:
        """
        Carga labels.json y devuelve lista ordenada por índice [0, 1, 2, 3...]
        Formato esperado JSON: {"NombreClase": 0, ...}
        """
        if not os.path.exists(path):
            raise FileNotFoundError(f"❌ No se encontró labels.json en: {path}")

        with open(path, "r") as f:
            class_to_idx = json.load(f)
        
        # Invertir: {0: "NombreClase"}
        idx_to_class = {v: k for k, v in class_to_idx.items()}
        
        # Ordenar por índice numérico para asegurar consistencia
        sorted_indices = sorted(idx_to_class.keys())
        return [idx_to_class[i] for i in sorted_indices]

    @staticmethod
    def _softmax(z: np.ndarray) -> np.ndarray:
        """Softmax numéricamente estable."""
        z = z - z.max(axis=1, keepdims=True)
        e = np.exp(z)
        return e / e.sum(axis=1, keepdims=True)

    def infer_logits(self, x: np.ndarray) -> np.ndarray:
        """Ejecuta la sesión de ONNX."""
        # Asegurar float32
        x = x.astype(np.float32, copy=False)
        return self.session.run([self.output_name], {self.input_name: x})[0]

    def predict_rgb(self, rgb: np.ndarray) -> Dict[str, float]:
        """Recibe imagen RGB (H,W,3), devuelve diccionario con probabilidades."""
        # 1. Normalizar y transponer (H,W,C -> 1,C,H,W)
        x = to_tensor_nchw_norm(rgb)
        
        # 2. Inferencia
        logits = self.infer_logits(x)
        
        # 3. Probabilidades
        probs = self._softmax(logits)[0]
        
        # 4. Mapeo a nombres legibles
        result = {}
        for i in range(len(self.labels)):
            long_name = self.labels[i]
            # Usar mapping corto si existe, sino el largo
            short_name = CLASS_NAME_MAPPING.get(long_name, long_name)
            result[short_name] = float(probs[i])
            
        return result

    def predict_from_img(self, img: np.ndarray) -> Dict:
        """
        Punto de entrada principal.
        img: Array de OpenCV (puede ser BGR, GRAY, etc).
        Retorna estructura completa con top_class.
        """
        # 1. Preprocesamiento (Resize + Padding + RGB)
        processed_rgb = minimal_preprocess(img)
        
        # 2. Predicción
        probs_map = self.predict_rgb(processed_rgb)
        
        # 3. Identificar ganadora
        top_class = max(probs_map, key=probs_map.get)
        
        return {
            "top_class": top_class,
            "confidence": probs_map[top_class],
            "probs": probs_map
        }

# --- INSTANCIA GLOBAL (SINGLETON) ---
# Al importar este archivo, se carga el modelo UNA sola vez.
# El controller importará esta variable 'inference_service'.
try:
    inference_service = InferenceService()
except FileNotFoundError as fnfe:
    print(f"❌ CRÍTICO: Archivo de modelo no encontrado. {fnfe}")
    print(f"   Verifica que MODEL_PATH sea correcto en app/core/settings.py")
    inference_service = None
except Exception as e:
    print(f"❌ CRÍTICO: No se pudo cargar el modelo ONNX. Error: {e}")
    print(f"   Detalles del error: {type(e).__name__}")
    import traceback
    traceback.print_exc()
    # Esto permite que la app arranque aunque falle el modelo (para debuggear otras cosas),
    # pero fallará si intentan predecir.
    inference_service = None