from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import json
import time
import uuid
import os
from pathlib import Path

from app.core.settings import ALLOWED_ORIGINS
from app.api.ecg import router as ecg_router

app = FastAPI(title="ECG Inference API", version="1.0.0")

# 📁 Carpeta de dumps (temporal en Railway)
DUMP_DIR = Path("/tmp/request_dumps")
DUMP_DIR.mkdir(parents=True, exist_ok=True)

# 📁 Carpeta de resultados por clase (basada en PROJECT_ROOT del settings)
PROJECT_ROOT = os.getenv("PROJECT_ROOT", "/tmp/ecg_results")
PROJECT_ROOT_PATH = Path(PROJECT_ROOT)
PROJECT_ROOT_PATH.mkdir(parents=True, exist_ok=True)

# 📁 Crear subcarpetas para cada clase predicha
CLASSES = [
    "Infarction",
    "Abnormal_Heartbeat", 
    "History_MI",
    "Normal"
]
for class_name in CLASSES:
    class_dir = PROJECT_ROOT_PATH / class_name
    class_dir.mkdir(parents=True, exist_ok=True)

print(f"✅ Carpetas de resultados inicializadas en: {PROJECT_ROOT}")


@app.middleware("http")
async def dump_full_request(request: Request, call_next):
    body_bytes = await request.body()

    request_id = str(uuid.uuid4())
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    dump = {
        "request_id": request_id,
        "timestamp": timestamp,
        "method": request.method,
        "path": request.url.path,
        "query": request.url.query,
        "client": request.client.host if request.client else None,
        "headers": dict(request.headers),
        "body": None
    }

    try:
        dump["body"] = json.loads(body_bytes.decode("utf-8"))
    except Exception:
        dump["body"] = body_bytes.decode("utf-8", errors="ignore")

    dump_file = DUMP_DIR / f"{timestamp.replace(':','-')}_{request_id}.json"
    dump_file.write_text(json.dumps(dump, indent=2, ensure_ascii=False))

    print(f"[REQUEST DUMPED] {dump_file}")

    response = await call_next(request)
    return response

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGINS] if ALLOWED_ORIGINS != "*" else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(ecg_router, prefix="/api")
