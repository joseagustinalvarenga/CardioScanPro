import requests
import base64
import time
import sys
import os

# Usar una imagen real de clase Normal
IMG_PATH = "datasets/dataset_scan/train/Normal Person ECG Images (284x12=3408)/Normal(10).jpg"

if not os.path.exists(IMG_PATH):
    print(f"No existe {IMG_PATH}")
    sys.exit(1)

with open(IMG_PATH, "rb") as f:
    raw = f.read()
    b64_data = base64.b64encode(raw).decode("utf-8")

# Prefijo data uri opcional, pero mejor probar sin él si el script original lo soporta
# O con él. El script `preprocess.py` soporta ambos.
B64_STR = b64_data 

payload = {
    "image": B64_STR,
    "clinical": {
        "name": "TEST_PATIENT_NORMAL",
        "age": 65,
        "sintomaPrincipal": "dolor pecho",
        "inicio": "subito",
        "desencadenante": "esfuerzo",
        "medicacion": "no",
        "antecedentes": {"hipertension": True, "diabetes": False},
        "otrasCond": {}
    }
}

print(f"2. Enviando request a /api/analyze con imagen real ({len(B64_STR)} chars)...")
start = time.time()
try:
    r = requests.post("http://localhost:8000/api/analyze", json=payload, timeout=60)
    elapsed = time.time() - start
    print(f"\n✅ Terminado en {elapsed:.2f}s")
    print(f"Status Code: {r.status_code}")
    print("Response Body:")
    import json
    try:
        parsed = r.json()
        print(json.dumps(parsed, indent=2))
    except:
        print(r.text)
except Exception as e:
    print(f"❌ Error: {e}")
