"""Double-click me to start the arena rock show. Esc stops it."""
import subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
try:
    code = subprocess.call([str(here / ".venv" / "Scripts" / "python.exe"), str(here / "play.py"), "--show", "prayer", *sys.argv[1:]], cwd=here)
except KeyboardInterrupt:
    code = 0
if code and sys.stdin.isatty():
    input("\nSomething went wrong (see above). Press Enter to close.")
