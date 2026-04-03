# Ensure the smanet package (src/smanet) is importable when running pytest from project root.
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
src = root / "src"
if str(src) not in sys.path:
    sys.path.insert(0, str(src))
root_str = str(root)
while root_str in sys.path:
    sys.path.remove(root_str)
sys.path.insert(0, str(src))
