import sys
import os

sys.path.append(os.getcwd())

try:
    print("Attempting to import app.api.ecg...")
    from app.api import ecg
    print("Import successful!")
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
