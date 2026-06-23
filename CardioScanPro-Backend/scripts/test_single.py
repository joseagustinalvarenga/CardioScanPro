import sys
import os
import cv2

# Agregar raíz del proyecto al path para poder importar 'app'
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.inference_service import inference_service

def main():
    if len(sys.argv) < 2:
        print("Uso: python scripts/test_single.py <ruta_imagen>")
        sys.exit(1)

    img_path = sys.argv[1]
    if not os.path.exists(img_path):
        print(f"❌ Error: No existe el archivo {img_path}")
        sys.exit(1)

    print(f"📂 Cargando imagen: {img_path}")
    # Leer con OpenCV
    img = cv2.imread(img_path)
    
    if img is None:
        print("❌ Error: No se pudo leer la imagen. Verifica que sea un formato de imagen válido.")
        sys.exit(1)

    if inference_service is None:
        print("❌ Error: El servicio de inferencia no se inicializó correctamente (modelo no encontrado?).")
        sys.exit(1)

    print("🧠 Analizando...")
    try:
        # Realizar predicción
        result = inference_service.predict_from_img(img)
        
        print("\n" + "="*30)
        print("       RESULTADO DE PREDICCIÓN")
        print("="*30)
        print(f"🏆 Clase:     {result['top_class']}")
        print(f"📊 Confianza: {result['confidence']:.2%}")
        print("="*30 + "\n")
        
    except Exception as e:
        print(f"❌ Error durante la inferencia: {e}")

if __name__ == "__main__":
    main()