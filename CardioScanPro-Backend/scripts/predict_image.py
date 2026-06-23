import sys
import pathlib
import base64
import requests
import json

# Configuración
API_URL = "http://localhost:8000/api/predict"

def main():
    if len(sys.argv) < 2:
        print("Uso: python scripts/predict_image.py <ruta_de_la_imagen>")
        sys.exit(1)

    img_path = pathlib.Path(sys.argv[1])
    
    if not img_path.exists():
        print(f"❌ Error: El archivo '{img_path}' no existe.")
        sys.exit(1)

    print(f"🖼 Procesando imagen: {img_path.name} ...")

    try:
        # Codificar a Base64
        raw_bytes = img_path.read_bytes()
        b64_string = base64.b64encode(raw_bytes).decode("utf-8")

        # Enviar a la API
        payload = {"image_b64": b64_string}
        response = requests.post(API_URL, json=payload, timeout=30)

        if response.status_code == 200:
            result = response.json()
            print("\n✅ Predicción Exitosa:")
            print(json.dumps(result, indent=2))
            
            # Mostrar resumen simple
            if "top_class" in result:
                print(f"\n🏆 Clase Predicha: {result['top_class']}")
                if "confidence" in result:
                    print(f"📊 Confianza: {result['confidence']:.2%}")
        else:
            print(f"\n❌ Error de la API ({response.status_code}):")
            print(response.text)

    except Exception as e:
        print(f"\n❌ Ocurrió un error inesperado: {e}")

if __name__ == "__main__":
    main()
