from app.core.llm_engine import LLMEngine
from app.core.model_manager import ModelManager
from app.core.prompts import STYLES
from app.core.text_assistant import TextAssistant
from app.core.translation_engine import TranslationEngine

LANGS = {"en", "ar", "arz"}

HELP = """Commands:
  <text>                          chat
  /explain <word or phrase>       explain a word or expression
  /correct <text>                 fix grammar
  /rephrase [style] <text>        styles: formal, casual, simple, short
  /translate [en|ar|arz] <text>   translate (target optional)
  /lang auto|en|ar|arz            reply language
  /new                            start a fresh conversation
  /help, /exit"""


def stream_chat(assistant: TextAssistant, text: str) -> None:
    for chunk in assistant.chat_stream(text):
        print(chunk, end="", flush=True)
    print()


def run_translate(assistant: TextAssistant, rest: str) -> None:
    first, _, tail = rest.partition(" ")
    tgt = None
    if first.lower() in LANGS:
        tgt, rest = first.lower(), tail.strip()
    result = assistant.translate(rest, tgt=tgt)
    print(result.text)
    print(f"[{result.src} -> {result.tgt} | {result.seconds:.2f}s]")


def run_rephrase(assistant: TextAssistant, rest: str) -> None:
    first, _, tail = rest.partition(" ")
    if first.lower() in STYLES:
        print(assistant.rephrase(tail, first.lower()))
    else:
        print(assistant.rephrase(rest))


def dispatch(assistant: TextAssistant, line: str) -> bool:
    if not line.startswith("/"):
        stream_chat(assistant, line)
        return True
    command, _, rest = line.partition(" ")
    command = command.lower()
    rest = rest.strip()
    if command in {"/exit", "/quit"}:
        return False
    if command == "/help":
        print(HELP)
    elif command == "/new":
        assistant.reset()
        print("Started a new conversation.")
    elif command == "/lang":
        assistant.set_reply_lang(rest.lower())
        print(f"Reply language: {assistant.reply_lang}")
    elif command == "/explain":
        print(assistant.explain(rest))
    elif command == "/correct":
        print(assistant.correct(rest))
    elif command == "/rephrase":
        run_rephrase(assistant, rest)
    elif command == "/translate":
        run_translate(assistant, rest)
    else:
        print("Unknown command. Type /help.")
    return True


def main() -> None:
    manager = ModelManager()
    manager.register(LLMEngine())
    manager.register(TranslationEngine())
    assistant = TextAssistant(manager)
    print(HELP)
    while True:
        try:
            line = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not line:
            continue
        try:
            if not dispatch(assistant, line):
                break
        except (ValueError, RuntimeError) as exc:
            print(f"Error: {exc}")
    manager.unload_all()


if __name__ == "__main__":
    main()
