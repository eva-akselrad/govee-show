"""Double-click me to tell the shows which bulb is where. Esc quits."""
import subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
try:
    code = subprocess.call([str(here / ".venv" / "Scripts" / "python.exe"), str(here / "calibrate.py"), *sys.argv[1:]], cwd=here)
except KeyboardInterrupt:
    code = 0
if sys.stdin.isatty():
    input("\nPress Enter to close.")
