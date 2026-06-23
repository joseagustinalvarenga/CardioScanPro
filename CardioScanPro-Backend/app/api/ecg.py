from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import FileResponse
from pathlib import Path
import os
import io
import zipfile
import cv2
import json
from datetime import datetime

from app.services.preprocess import decode_b64_image
from app.services.inference_service import inference_service 
from app.services.risk_service import RiskService, ClinicalRequest

from app.models.schemas import PredictRequest, PredictResponse, AnalyzeRequest, AnalyzeResponse
import json


DUMP_DIR = Path("/tmp/request_dumps")

# from app.api.patterns import load_patterns_from_excel # Removed
# from app.api.evaluator import evaluate_risk # Removed

# Ruta Windows: usar raw string o Path
# PATTERNS_PATH = Path(r"C:\Users\usuario\Desktop\reglas_por_todas_las_combinaciones.xlsx") # Removed

# risk_patterns = load_patterns_from_excel(PATTERNS_PATH) # Removed

# Constante para la raíz del proyecto (usar variable de entorno o carpeta por defecto)
PROJECT_ROOT = os.getenv("PROJECT_ROOT", "/tmp/ecg_results")


router = APIRouter()
risk_service = RiskService()

@router.get("/health")
def health():
    model_status = inference_service is not None
    return {
        "status": "ok",
        "model_loaded": model_status,
        "message": "✅ API funcionando" if model_status else "❌ Modelo no cargado"
    }

@router.get("/health/debug")
def health_debug():
    """Endpoint de debug para diagnosticar problemas en Railway"""
    import sys
    
    debug_info = {
        "model_loaded": inference_service is not None,
        "python_version": sys.version,
        "working_directory": os.getcwd(),
        "base_dir": os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "model_path": os.getenv("MODEL_PATH", "NO CONFIGURADO"),
        "labels_path": os.getenv("LABELS_PATH", "NO CONFIGURADO"),
        "model_path_exists": os.path.exists(os.getenv("MODEL_PATH", "")),
        "labels_path_exists": os.path.exists(os.getenv("LABELS_PATH", "")),
        "project_root": PROJECT_ROOT,
        "project_root_exists": os.path.exists(PROJECT_ROOT),
    }
    
    # Intenta cargar los settings para ver qué rutas se calcularon
    try:
        from app.core import settings as settings_module
        debug_info["settings_model_path"] = settings_module.MODEL_PATH
        debug_info["settings_labels_path"] = settings_module.LABELS_PATH
        debug_info["settings_model_exists"] = os.path.exists(settings_module.MODEL_PATH)
        debug_info["settings_labels_exists"] = os.path.exists(settings_module.LABELS_PATH)
    except Exception as e:
        debug_info["settings_error"] = str(e)
    
    return debug_info

@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    if inference_service is None:
        raise HTTPException(status_code=503, detail="El modelo de IA no está disponible.")

    try:
        img = decode_b64_image(req.image_b64)
        result = inference_service.predict_from_img(img)
        return PredictResponse(
            top_class=result["top_class"],
            top_prob=result["confidence"],
            probs=result["probs"],
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest):
    if inference_service is None:
        raise HTTPException(status_code=503, detail="El modelo de IA no está disponible.")

    try:
        img = decode_b64_image(req.image)
        ia_result = inference_service.predict_from_img(img)

        top_class = ia_result["top_class"]
        probs = ia_result["probs"]

        clinical_req = ClinicalRequest(
            model_label=top_class,
            age=req.clinical.age,
            name=req.clinical.name,
            sintomaPrincipal=req.clinical.sintomaPrincipal,
            inicio=req.clinical.inicio,
            desencadenante=req.clinical.desencadenante,
            medicacion=req.clinical.medicacion,
            # Convertimos Dict[str, bool] -> List[str] con las keys que sean True
            antecedentes=[k for k, v in req.clinical.antecedentes.items() if v],
            otrasCond=[k for k, v in req.clinical.otrasCond.items() if v],
            model_confidence=ia_result["confidence"]
        )

        clinical_res = risk_service.evaluate(clinical_req)
        
        print("clinical_req:", clinical_req)
        # print("\n risk_patterns:", risk_patterns) # Removed
        print("\n IA Result:", ia_result)
        print("\n Clinical Result:", clinical_res)

        # --- Lógica de Guardado por Clase (IMAGEN + JSON) ---
        try:
            # 1. Determinar carpeta según la clase predicha
            class_name = ia_result["top_class"]
            # Sanitizar nombre de clase por seguridad (aunque suele venir limpio del modelo)
            safe_class_name = "".join([c for c in class_name if c.isalnum() or c in (' ', '_', '-')]).strip()
            target_dir = os.path.join(PROJECT_ROOT, safe_class_name)
            os.makedirs(target_dir, exist_ok=True)
            
            # 2. Definir nombre base (usando nombre de paciente)
            patient_name = req.clinical.name if req.clinical.name else "unknown_patient"
            # Limpiar nombre de archivo (reemplazar espacios y chars raros)
            clean_name = "".join([c for c in patient_name if c.isalnum() or c in (' ', '_', '-')]).strip()
            
            # Agregar timestamp (YYYYMMDD_HHMMSS)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename_base = f"{clean_name}_{timestamp}"
            
            # --- GUARDAR IMAGEN ---
            # Guardamos la imagen decodificada (img es numpy array BGR o RGB según decode)
            # decode_b64_image devuelve BGR por defecto de cv2.imdecode
            # Guardamos como PNG para no perder calidad
            image_filename = filename_base + ".png"
            image_save_path = os.path.join(target_dir, image_filename)
            cv2.imwrite(image_save_path, img) 
            print(f"Imagen guardada en: {image_save_path}")

            # --- GUARDAR JSON ---
            json_filename = filename_base + ".json"
            json_save_path = os.path.join(target_dir, json_filename)
            
            # Construir el objeto a guardar
            full_record = {
                "request": req.dict(),
                "analysis_result": {
                    "top_class": ia_result["top_class"],
                    "confidence": ia_result["confidence"],
                    "risk_level": clinical_res.risk_level,
                    "probs": probs,
                    "explanation": clinical_res.explanation
                },
                "image_path": str(image_filename) # Referencia relativa
            }
            
            with open(json_save_path, 'w', encoding='utf-8') as f:
                json.dump(full_record, f, indent=4, ensure_ascii=False)
                
            print(f"Request guardado en: {json_save_path}")

        except Exception as e:
            print(f"Error en bloque de guardado: {e}")
        # -----------------------------------

        return AnalyzeResponse(
            top_class=top_class,
            top_prob=ia_result["confidence"],
            probs=probs,
            risk_level=clinical_res.risk_level,
            recommendation=clinical_res.recommendation,
            explanation=clinical_res.explanation,
            score=clinical_res.score,
            score_breakdown=clinical_res.score_breakdown,
        )

    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def debug_enabled() -> bool:
    return os.getenv("DEBUG_REQUEST_DUMP") == "true"


@router.get("/debug/requests")
def list_dumps():
    if not debug_enabled():
        raise HTTPException(status_code=404)

    if not DUMP_DIR.exists():
        return []

    return sorted([f.name for f in DUMP_DIR.glob("*.json")])


@router.get("/debug/requests/{filename}")
def get_dump(filename: str):
    if not debug_enabled():
        raise HTTPException(status_code=404)

    file_path = DUMP_DIR / filename
    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Dump no encontrado (el contenedor pudo reiniciarse)"
        )

    return FileResponse(
        file_path,
        media_type="application/json",
        filename=filename
    )


# ===== NUEVOS ENDPOINTS PARA ACCEDER A RESULTDOS =====

@router.get("/results/list")
def list_results():
    """Lista todos los archivos de resultados guardados por clase"""
    project_root = Path(PROJECT_ROOT)
    if not project_root.exists():
        return {"message": "No hay resultados aún", "results": {}}
    
    results = {}
    for class_dir in project_root.iterdir():
        if class_dir.is_dir():
            # Listar todo lo que no sea oculto
            files = sorted([f.name for f in class_dir.iterdir() if not f.name.startswith('.')])
            results[class_dir.name] = files
    
    return {"project_root": PROJECT_ROOT, "results": results}





@router.get("/results/class/{class_name}")
def list_class_results(class_name: str):
    """Lista archivos de una clase específica"""
    class_dir = Path(PROJECT_ROOT) / class_name
    
    if not class_dir.exists():
        raise HTTPException(status_code=404, detail=f"Clase '{class_name}' no encontrada")
    
    files = sorted([f.name for f in class_dir.iterdir() if not f.name.startswith('.')])
    return {"class": class_name, "files": files, "count": len(files)}


@router.get("/results/download/class/{class_name}")
def download_class_results_zip(class_name: str):
    """Descarga todos los archivos (JSON + Imágenes) de una clase en un ZIP"""
    class_dir = Path(PROJECT_ROOT) / class_name
    
    if not class_dir.exists():
        raise HTTPException(status_code=404, detail=f"Clase '{class_name}' no encontrada")
    
    # MODIFICADO: Listar todos los archivos, no solo .json
    files = [f for f in class_dir.iterdir() if f.is_file() and not f.name.startswith('.')]
    
    if not files:
        raise HTTPException(status_code=404, detail=f"No hay archivos en la clase '{class_name}'")
    
    # Crear ZIP en memoria
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for file_path in files:
            # Añadir archivo al ZIP con su nombre
            zip_file.write(file_path, arcname=file_path.name)
    
    zip_buffer.seek(0)
    
    return Response(
        content=zip_buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=resultados_{class_name}.zip"}
    )


@router.get("/results/download/all")
def download_all_results_zip():
    """Descarga todos los resultados de todas las clases en un ZIP"""
    project_root = Path(PROJECT_ROOT)
    
    print(f"DEBUG: Iniciando descarga masiva desde: {project_root}")

    if not project_root.exists():
        print("DEBUG: Root no existe")
        raise HTTPException(status_code=404, detail="No hay resultados guardados aún")
    
    # Recolectar todos los archivos usando os.walk para mayor control
    files_to_zip = []
    
    for root, dirs, files in os.walk(str(project_root)):
        for file in files:
            if file.startswith('.'):
                continue
            
            abs_path = Path(root) / file
            files_to_zip.append(abs_path)
    
    print(f"DEBUG: Archivos encontrados: {len(files_to_zip)}")
    
    if not files_to_zip:
        raise HTTPException(status_code=404, detail="No hay archivos de resultados")
    
    # Crear ZIP en memoria
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for file_path in files_to_zip:
            # Mantener estructura relativa: root/Class/file.png -> Class/file.png
            relative_path = file_path.relative_to(project_root)
            zip_file.write(file_path, arcname=str(relative_path))
            print(f"DEBUG: Agregado al zip: {relative_path}")
    
    zip_buffer.seek(0)
    
    return Response(
        content=zip_buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=resultados_todos.zip"}
    )


@router.get("/results/{class_name}/{filename}")
def get_result(class_name: str, filename: str):
    """Descarga un archivo de resultado específico"""
    file_path = Path(PROJECT_ROOT) / class_name / filename
    
    # Validación de seguridad (evitar directory traversal)
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Archivo no encontrado")
    
    if not str(file_path).startswith(str(Path(PROJECT_ROOT).resolve())):
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    return FileResponse(
        file_path,
        media_type="application/octet-stream", # Genérico para servir imagen o json
        filename=filename
    )
