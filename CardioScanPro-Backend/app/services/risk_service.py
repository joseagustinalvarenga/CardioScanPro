import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List, Dict, Any

CONFIG_PATH = Path(__file__).parent.parent / "core" / "risk_config.json"

def translate_class(raw_cls: str) -> str:
    if not raw_cls:
        return "Desconocido"
    cls = raw_cls.strip().lower()
    if cls == "normal":
        return "Normal"
    if cls in ["abnormal_heartbeat", "abnormal", "anormal"]:
        return "Latido Anormal"
    if cls in ["myocardial infarction", "mi"]:
        return "Infarto de Miocardio"
    if cls in ["history_mi", "history of mi"] or "history" in cls:
        return "Antecedente de Infarto"
    if "infarction" in cls:
        return "Infarto de Miocardio"
    return raw_cls

@dataclass
class ClinicalRequest:
    """
    Datos de entrada para el módulo de riesgo.
    """
    model_label: str
    age: Optional[int]
    name: str = ""
    sintomaPrincipal: str = ""
    inicio: str = ""
    desencadenante: str = ""
    medicacion: str = ""
    antecedentes: List[str] = field(default_factory=list)
    otrasCond: List[str] = field(default_factory=list)
    model_confidence: float = 1.0

    @property
    def has_otras_cond(self) -> bool:
        return len(self.otrasCond) > 0

@dataclass
class ClinicalResult:
    """
    Resultado del motor de riesgo.
    """
    risk_level: str      # "ALTO" | "MODERADO" | "BAJO"
    recommendation: str
    explanation: str
    score: float
    score_breakdown: List[Dict[str, Any]]

class RiskService:
    def __init__(self, config_path: Path = CONFIG_PATH):
        self.config = self._load_config(config_path)

    def _load_config(self, path: Path) -> Dict[str, Any]:
        if not path.exists():
            # Fallback trivial o error, aquí optamos por error para notar el fallo
            raise FileNotFoundError(f"Risk config file not found at {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def evaluate(self, req: ClinicalRequest) -> ClinicalResult:
        pesos = self.config.get("pesos", {})
        thresholds = self.config.get("thresholds", {})
        reglas = self.config.get("reglas", [])
        
        score = 0.0
        explanations = []
        score_breakdown = []
        forced_level = None

        # 1. Puntaje por Clase ECG (Exact match) weighted by confidence
        clase_ecg_w = pesos.get("clase_ecg", {})
        # Normalizar label del modelo a las keys del config (e.g. Normal -> Normal)
        base_score = clase_ecg_w.get(req.model_label, 0)
        
        # Apply confidence factor
        # Score = Base * Confidence
        label_score = base_score * req.model_confidence
        
        score += label_score
        if label_score > 0:
            translated_lbl = translate_class(req.model_label)
            lbl = f"ECG {translated_lbl} (Base {base_score} * Conf {req.model_confidence:.2f})"
            explanations.append(f"{lbl} (+{label_score:.2f})")
            score_breakdown.append({
                "label": lbl,
                "pts": round(label_score, 2)
            })

        # 2. Puntaje por Síntoma Principal (Map or Fuzzy)
        sintoma_w = pesos.get("sintomaPrincipal", {})
        # Simple mapping heuristic
        s_score = 0
        s_key = "none"
        if req.sintomaPrincipal:
            s_key = "otros"
            s_lower = req.sintomaPrincipal.lower()
            if "dolor" in s_lower or "precordial" in s_lower: s_key = "dolor_precordial"
            elif "disnea" in s_lower or "falta de aire" in s_lower: s_key = "disnea"
            elif "síncope" in s_lower or "desmayo" in s_lower or "sincope" in s_lower: s_key = "sincope"
            elif "palpita" in s_lower: s_key = "palpitaciones"
            elif "mareo" in s_lower: s_key = "mareos"
            
            s_score = sintoma_w.get(s_key, 0)
            score += s_score
            if s_score > 0:
                explanations.append(f"Síntoma '{s_key}' (+{s_score})")
                score_breakdown.append({
                    "label": f"Síntoma '{s_key}'",
                    "pts": s_score
                })

        # 3. Inicio
        inicio_w = pesos.get("inicio", {})
        i_key = req.inicio.lower() # subito vs progresivo
        # Fallback if empty or mismatch
        i_score = inicio_w.get(i_key, 0)
        score += i_score
        if i_score > 0:
            explanations.append(f"Inicio {i_key} (+{i_score})")
            score_breakdown.append({
                "label": f"Inicio {i_key}",
                "pts": i_score
            })

        # 4. Medicación
        med_w = pesos.get("medicacion", {})
        # Map generic strings to si/no if needed, assuming input is somewhat clean or normalized
        m_key = "si" if req.medicacion.lower() in ["si", "yes", "true"] else "no"
        m_score = med_w.get(m_key, 0)
        score += m_score
        if m_score > 0:
            explanations.append(f"Medicación (+{m_score})")
            score_breakdown.append({
                "label": "Medicación",
                "pts": m_score
            })

        # 5. Edad (Bandas)
        if req.age is not None:
            edad_bandas = pesos.get("edad_bandas", [])
            applied_age_band = None
            
            matching_bands = []
            for band in edad_bandas:
                min_v = band.get("min", float("-inf"))
                max_v = band.get("max", float("inf"))
                if min_v <= req.age <= max_v:
                    matching_bands.append(band)
            
            if matching_bands:
                applied_age_band = max(matching_bands, key=lambda x: x.get("add", 0))
            
            if applied_age_band:
                score += applied_age_band["add"]
                lbl = f"{applied_age_band['label']} ({req.age} años)"
                explanations.append(f"{lbl} (+{applied_age_band['add']})")
                score_breakdown.append({
                    "label": lbl,
                    "pts": applied_age_band["add"]
                })

        # 6. Antecedentes (Bandas)
        ant_bandas = pesos.get("antecedentes_bandas", [])
        ant_count = len(req.antecedentes)
        applied_band = None
        for band in sorted(ant_bandas, key=lambda x: x["min"], reverse=True):
            if ant_count >= band["min"]:
                applied_band = band
                break
        
        if applied_band:
            score += applied_band["add"]
            explanations.append(f"{applied_band['label']} (+{applied_band['add']})")
            score_breakdown.append({
                "label": applied_band['label'],
                "pts": applied_band["add"]
            })

        # 6. Otras Condiciones
        if req.has_otras_cond:
            oc_score = pesos.get("otrasCond_any", 0)
            score += oc_score
            explanations.append(f"Otras condiciones (+{oc_score})")
            score_breakdown.append({
                "label": "Otras condiciones",
                "pts": oc_score
            })

        # 7. Reglas Especiales
        for rule in reglas:
            conditions_met = True
            when = rule.get("when", {})
            
            # Check conditions
            if "clase_ecg" in when and when["clase_ecg"] != req.model_label:
                conditions_met = False
            
            if "inicio" in when and when["inicio"] != req.inicio.lower():
                conditions_met = False
            
            if "sintomaPrincipal_in" in when:
                if s_key not in when["sintomaPrincipal_in"]:
                    conditions_met = False
            
            if "antecedentes_min" in when:
                if len(req.antecedentes) < when["antecedentes_min"]:
                    conditions_met = False
            
            if "otrasCond_any" in when:
                if when["otrasCond_any"] is True and not req.has_otras_cond:
                    conditions_met = False

            if conditions_met:
                if "force_level" in rule:
                    forced_level = rule["force_level"]
                    explanations.append(f"[REGLA] {rule['explanation']} (Nivel: {forced_level})")
                if "add" in rule:
                    add_val = rule["add"]
                    score += add_val
                    explanations.append(f"[REGLA] {rule['explanation']} (+{add_val})")
                    score_breakdown.append({
                        "label": f"[REGLA] {rule['explanation']}",
                        "pts": add_val
                    })

        # Determinación Final
        risk_level = "BAJO"
        if forced_level:
            risk_level = forced_level
        else:
            if score >= thresholds.get("alto_min", 10):
                risk_level = "ALTO"
            elif score >= thresholds.get("moderado_min", 5):
                risk_level = "MODERADO"
            else:
                risk_level = "BAJO"

        rec_map = self.config.get("recomendaciones", {})
        recommendation = rec_map.get(risk_level, "Sin recomendación específica.")

        # Consolidar explicación
        full_explanation = f"Score Total: {score}. Detalle: " + "; ".join(explanations)
        
        # LOGGING PARA DEBUG / TESIS
        print(f"\n--- Evaluación de Riesgo para: {req.model_label} ---")
        print(f"Inputs: Sintoma='{req.sintomaPrincipal}', Inicio='{req.inicio}', Ant={len(req.antecedentes)}")
        for log_line in explanations:
            print(f"  -> {log_line}")
        print(f"  => SCORE TOTAL: {score}")
        print(f"  => Nivel: {risk_level}")
        print("-----------------------------------------------------\n")

        return ClinicalResult(
            risk_level=risk_level,
            recommendation=recommendation,
            explanation=full_explanation,
            score=round(score, 2),
            score_breakdown=score_breakdown
        )
