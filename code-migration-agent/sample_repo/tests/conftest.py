import sys
from pathlib import Path

# Ensure workspace root is importable regardless of pytest working directory
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
