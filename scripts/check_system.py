import platform
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import psutil

from app.config import settings
from app.core.llm_engine import ollama_available


def main() -> None:
    ram = psutil.virtual_memory()
    disk = shutil.disk_usage(settings.root)
    py_ok = (3, 10) <= sys.version_info[:2] <= (3, 12)

    print(
        f"Python        : {platform.python_version()} "
        f"{'OK' if py_ok else 'USE 3.10-3.12'}"
    )
    print(f"OS            : {platform.system()} {platform.release()}")
    print(f"CPU           : {platform.processor()}")
    print(
        f"Cores         : "
        f"{psutil.cpu_count(logical=False)} physical / "
        f"{psutil.cpu_count(logical=True)} logical"
    )
    print(f"RAM total     : {ram.total / 1024**3:.1f} GB")
    print(f"RAM available : {ram.available / 1024**3:.1f} GB")
    print(f"Disk free     : {disk.free / 1024**3:.1f} GB")
    print(
        f"Ollama        : "
        f"{'reachable' if ollama_available() else 'NOT reachable'}"
    )
    print(f"LLM model     : {settings.llm_model}")


if __name__ == "__main__":
    main()
