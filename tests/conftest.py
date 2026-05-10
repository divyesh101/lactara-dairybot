"""Pytest config — make the repo root importable so `import safety` etc. work."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Stop tests from hitting Chroma's optional telemetry on import
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
