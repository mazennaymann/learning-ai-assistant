import time
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import psutil

from app.core.llm_engine import LLMEngine
from app.core.model_manager import ModelManager


PROMPTS = {
    "en": (
        "Explain the difference between 'affect' and 'effect' "
        "in three sentences."
    ),
    "ar": "اشرح لي الفرق بين كلمتي 'يعلم' و'يعرف' في ثلاث جمل.",
}


def ollama_ram_gb() -> float:
    total = 0
    for proc in psutil.process_iter(["name", "memory_info"]):
        name = (proc.info["name"] or "").lower()
        if "ollama" in name and proc.info["memory_info"]:
            total += proc.info["memory_info"].rss
    return total / 1024**3


def main() -> None:
    manager = ModelManager()
    manager.register(LLMEngine())

    started = time.perf_counter()
    engine = manager.get("llm")
    print(f"load time      : {time.perf_counter() - started:.1f} s")
    print(f"Ollama RAM     : {ollama_ram_gb():.2f} GB")

    for lang, prompt in PROMPTS.items():
        reply = engine.chat(
            [{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        stats = engine.last_stats
        print(
            f"\n[{lang}] first token: "
            f"{stats['first_token_sec']:.2f} s | "
            f"{stats['tokens_per_sec']:.1f} tok/s | "
            f"{int(stats['tokens'])} tokens"
        )
        print(reply)

    manager.unload_all()
    print(f"\nafter unload RAM: {ollama_ram_gb():.2f} GB")


if __name__ == "__main__":
    main()
