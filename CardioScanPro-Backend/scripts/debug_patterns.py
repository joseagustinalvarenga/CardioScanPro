import sys
import os
from pathlib import Path

sys.path.append(os.getcwd())

from app.api.patterns import load_patterns_from_excel

# Define path (same as in ecg.py)
PATTERNS_PATH = Path(r"C:\Users\usuario\Desktop\patrones_riesgo_ecg_con_descripciones.xlsx")

def debug_load():
    if not PATTERNS_PATH.exists():
        print(f"ERROR: File not found at {PATTERNS_PATH}")
        return

    print(f"Loading from: {PATTERNS_PATH}")
    
    try:
        patterns = load_patterns_from_excel(PATTERNS_PATH)
        print(f"Successfully loaded {len(patterns)} patterns.")
        
        if patterns:
            print("\n--- FIRST PATTERN ---")
            print(patterns[0].model_dump_json(indent=2))
            
            print("\n--- LAST PATTERN ---")
            print(patterns[-1].model_dump_json(indent=2))
            
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_load()
