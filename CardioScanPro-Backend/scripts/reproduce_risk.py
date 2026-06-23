import sys
import os

# Añadir el directorio raíz al path para poder importar app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.risk_service import RiskService, ClinicalRequest

def test_risk_scenarios():
    service = RiskService()
    
    scenarios = [
        # 1. MI (Infarction) -> Force ALTO
        {"label": "Infarction", "name": "Infarction (Force High)"},
        
        # 2. Abnormal + Subito + Dolor
        # Base(4) + Dolor(4) + Subito(2) + Rule(3) = 13 -> ALTO
        {
            "label": "Abnormal_Heartbeat", 
            "chest_pain": True,
            "inicio": "subito",
            "name": "Abnormal + Subito + Dolor (Score ~13)"
        },
        
        # 3. Normal + Dolor + 1 Antecedente
        # Base(0) + Dolor(4) + Ant(1) + Rule(3) = 8 -> MODERADO
        {
            "label": "Normal", 
            "chest_pain": True,
            "hypertension": True,
            "name": "Normal + Dolor + 1 Ant (Score ~8)"
        },

        # 4. Normal Low
        # Base(0) -> BAJO
        {
            "label": "Normal", 
            "name": "Normal (Low)"
        },

        # 5. History_MI + OtrasCond
        # Base(6) + Otras(3) + Rule(2) = 11 -> ALTO
        {
            "label": "History_MI",
            "otrasCond": True,
            "name": "History_MI + Otras (Score ~11)"
        },

        # 6. Age Test (70 years old) -> >=50 and >=65
        # Base(Abnormal=4) + Age>=65(3) = 7
        {
            "label": "Abnormal_Heartbeat",
            "age": 70,
            "name": "Abnormal + Age 70 (Score ~7)"
        },

        # 7. Age Test < 50 (40 years old) -> max 49
        # Base(Abnormal=4) + Age<50(1) = 5 -> MODERADO
        {
            "label": "Abnormal_Heartbeat",
            "age": 40,
            "name": "Abnormal + Age 40 (Score ~5)"
        },

        # 8. Age Test = 50 (>=50)
        # Base(Abnormal=4) + Age>=50(2) = 6 -> MODERADO
        {
            "label": "Abnormal_Heartbeat",
            "age": 50,
            "name": "Abnormal + Age 50 (Score ~6)"
        },

        # 9. Confidence Test (High)
        # Infarction(8) * 0.9 = 7.2. Force rule applies?
        # Rule says: "Infarction force ALTO" if class is Infarction. 
        # So it should be ALTO anyway. 
        # Let's test Abnormal(4). 4 * 0.5 = 2. vs 4 * 1.0 = 4.
        {
            "label": "Abnormal_Heartbeat",
            "confidence": 1.0,
            "name": "Abnormal Conf 1.0 (Base 4 * 1 = 4)"
        },
        {
            "label": "Abnormal_Heartbeat",
            "confidence": 0.5,
            "name": "Abnormal Conf 0.5 (Base 4 * 0.5 = 2)"
        }
    ]

    print(f"{'SCENARIO':<40} | {'RISK':<10} | {'RECOMMENDATION'}")
    print("-" * 100)

    for s in scenarios:
        # Mapping boolean flags to text for ClinicalRequest
        sintoma = ""
        antecedentes = []
        otras = []
        
        if s.get("chest_pain"):
            sintoma = "dolor de pecho" # maps to dolor_precordial
        
        if s.get("hypertension"):
            antecedentes.append("hipertensión")
            
        if s.get("otrasCond"):
            otras.append("neumonía") # example

        req = ClinicalRequest(
            model_label=s["label"],
            age=s.get("age"),
            sintomaPrincipal=sintoma,
            inicio=s.get("inicio", ""),
            antecedentes=antecedentes,
            otrasCond=otras,
            model_confidence=s.get("confidence", 1.0)
        )
        
        res = service.evaluate(req)
        print(f"{s['name']:<40} | {res.risk_level:<10} | {res.recommendation}")

if __name__ == "__main__":
    test_risk_scenarios()
