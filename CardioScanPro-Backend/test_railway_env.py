#!/usr/bin/env python3
"""
Script para simular el ambiente de Railway y testear la carga del modelo.
"""

import os
import sys

# Simular que estamos en un directorio diferente (como en Railway)
# Cambiar a un directorio temporal para testear path resolution
original_dir = os.getcwd()
test_dir = "/tmp/railway_test"
os.makedirs(test_dir, exist_ok=True)

print("=" * 70)
print("SIMULACIÓN DE AMBIENTE RAILWAY")
print("=" * 70)

print(f"\n📍 Directorio original: {original_dir}")
print(f"📍 Directorio simulado Railway: {test_dir}")

# La app se despliega en /app en Railway
# Simular que estamos ejecutando desde ese directorio
os.chdir(original_dir)  # Asegurar que estamos en el directorio correcto

print(f"📍 Directorio de trabajo actual: {os.getcwd()}")

print("\n" + "=" * 70)
print("INTENTO DE CARGA DEL MODELO")
print("=" * 70 + "\n")

sys.path.insert(0, os.getcwd())

# Intentar importar y cargar
try:
    from app.core.settings import MODEL_PATH, LABELS_PATH
    print(f"✅ Settings importados correctamente")
    print(f"   MODEL_PATH: {MODEL_PATH}")
    print(f"   LABELS_PATH: {LABELS_PATH}")
    print(f"   Model exists: {os.path.exists(MODEL_PATH)}")
    print(f"   Labels exist: {os.path.exists(LABELS_PATH)}")
    
    from app.services.inference_service import inference_service
    
    if inference_service is None:
        print("\n❌ PROBLEMA: inference_service es None")
        print("   El modelo no se cargó correctamente")
    else:
        print(f"\n✅ Modelo cargado exitosamente!")
        print(f"   Clases: {inference_service.labels}")
        
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
