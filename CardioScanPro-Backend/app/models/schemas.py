from typing import Dict, Optional, List, Any

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    image_b64: str = Field(
        ...,
        description="Imagen en base64 (PNG/JPEG), ya escaneada"
    )


class PredictResponse(BaseModel):
    top_class: str
    top_prob: float
    probs: Dict[str, float]


class ClinicalData(BaseModel):
    name: str = Field(..., description="Nombre del paciente")
    age: Optional[int] = Field(None, description="Edad del paciente")
    sintomaPrincipal: str = Field(..., description="Síntoma principal reportado")
    inicio: str = Field(..., description="Tiempo de inicio de síntomas")
    desencadenante: str = Field(..., description="Factor desencadenante")
    medicacion: str = Field(..., description="'si', 'no' o ''")
    antecedentes: Dict[str, bool] = Field(..., description="Mapa de antecedentes (true/false)")
    otrasCond: Dict[str, bool] = Field(..., description="Mapa de otras condiciones (true/false)")


class AnalyzeRequest(BaseModel):
    image: str = Field(..., description="Imagen en base64")
    clinical: ClinicalData


class AnalyzeResponse(BaseModel):
    top_class: str
    top_prob: float
    probs: Dict[str, float]
    risk_level: str
    recommendation: str
    explanation: str
    score: float
    score_breakdown: List[Dict[str, Any]]


class RiskPattern(BaseModel):
    ai_label: Optional[str]
    age_min: Optional[int]
    age_max: Optional[int]
    chest_pain: Optional[bool]
    hypertension: Optional[bool]
    diabetes: Optional[bool]
    dizziness: Optional[bool]

    risk_level: str
    recommendation: str
    explanation: str
