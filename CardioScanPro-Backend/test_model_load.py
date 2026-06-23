#!/usr/bin/env python3
"""
Script para verificar que el modelo ONNX se carga correctamente.
"""

import sys
import os

# Asegurar que estamos en el directorio correcto
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print("VERIFICACIÓN DE CARGA DE MODELO ONNX")
print("=" * 70)

# Verificar rutas
from app.core.settings import MODEL_PATH, LABELS_PATH

print(f"\n✅ Settings importado correctamente")
print(f"   MODEL_PATH: {MODEL_PATH}")
print(f"   LABELS_PATH: {LABELS_PATH}")

# Intentar cargar el servicio de inferencia
print("\n⏳ Intentando cargar InferenceService...")

from app.services.inference_service import inference_service

if inference_service is not None:
    print("✅ ¡Modelo cargado exitosamente!")
    print(f"   Clases disponibles: {inference_service.labels}")
    print(f"   Input name: {inference_service.input_name}")
    print(f"   Output name: {inference_service.output_name}")
else:
    print("❌ ¡El modelo NO se cargó! inference_service es None")
    print("   Revisa los logs arriba para más detalles.")

print("\n" + "=" * 70)
