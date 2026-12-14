import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.model_manager import ModelManager
from app.core.translation_engine import TranslationEngine


LANGS = ["en", "ar", "arz"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Local translation: en / ar / arz"
    )
    parser.add_argument(
        "text",
        nargs="?",
        help="Text to translate. Omit for interactive mode.",
    )
    parser.add_argument("--from", dest="src", choices=LANGS)
    parser.add_argument("--to", dest="tgt", choices=LANGS)
    parser.add_argument(
        "--egyptian",
        action="store_true",
        help="Target Egyptian Arabic when translating from English",
    )
    parser.add_argument("--no-glossary", action="store_true")
    return parser


def show(
    engine: TranslationEngine,
    text: str,
    args: argparse.Namespace,
) -> None:
    result = engine.translate(
        text,
        src=args.src,
        tgt=args.tgt,
        dialect=args.egyptian,
        use_glossary=not args.no_glossary,
    )
    print(result.text)
    print(
        f"[{result.src} -> {result.tgt} | {result.seconds:.2f}s | "
        f"glossary hits: {result.glossary_hits} | "
        f"fallbacks: {result.glossary_fallbacks}]"
    )


def main() -> None:
    args = build_parser().parse_args()
    manager = ModelManager()
    manager.register(TranslationEngine())
    engine = manager.get("translation")

    if args.text:
        show(engine, args.text, args)
        manager.unload_all()
        return

    print("Type text to translate. Type 'exit' to quit.")
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if line.lower() in {"exit", "quit"}:
            break
        if line:
            show(engine, line, args)
    manager.unload_all()


if __name__ == "__main__":
    main()
