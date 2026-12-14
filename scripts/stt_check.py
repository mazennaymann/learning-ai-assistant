import argparse
import queue
import sys
import time
from pathlib import Path

from app.audio.mic import MicStream
from app.audio.segmenter import SegmentEvent, UtteranceSegmenter
from app.audio.vad import VoiceActivityDetector
from app.audio.wav import load_wav
from app.config import settings
from app.core.model_manager import ModelManager
from app.core.stt_engine import SpeechToTextEngine, TranscriptionResult

LANGS = ["auto", "en", "ar", "arz"]


def load_engine() -> tuple[ModelManager, SpeechToTextEngine]:
    manager = ModelManager()
    manager.register(SpeechToTextEngine())
    started = time.perf_counter()
    engine = manager.get("stt")
    print(f"model loaded in {time.perf_counter() - started:.1f}s")
    return manager, engine


def describe(result: TranscriptionResult) -> str:
    text = result.text or "(no speech recognized)"
    return (
        f"[{result.language or '-'} {result.language_probability:.0%}] {text}\n"
        f"    stt: {result.seconds:.2f}s for "
        f"{result.audio_seconds:.1f}s of audio (x{result.realtime_factor:.2f})"
    )


def cmd_files(args: argparse.Namespace) -> None:
    paths = [Path(path) for path in args.paths]
    if not paths:
        paths = sorted(settings.recordings_dir.glob("utterance_*.wav"))
    if not paths:
        raise FileNotFoundError(
            "No recordings found. Run: python -m scripts.audio_check vad"
        )
    manager, engine = load_engine()
    for path in paths:
        audio, rate = load_wav(path)
        if rate != settings.audio_sample_rate:
            raise ValueError(
                f"{path.name}: expected {settings.audio_sample_rate} Hz, got {rate} Hz"
            )
        print(f"\n{path.name}")
        print(describe(engine.transcribe(audio, args.lang)))
    manager.unload_all()


def cmd_live(args: argparse.Namespace) -> None:
    manager, engine = load_engine()
    vad = VoiceActivityDetector()
    segmenter = UtteranceSegmenter.from_settings()
    started = time.monotonic()

    def show(event: SegmentEvent) -> None:
        if event.kind != "end":
            return
        stamp = time.monotonic() - started
        print(f"\n[{stamp:5.1f}s] heard {event.seconds:.1f}s")
        print(describe(engine.transcribe(event.audio, args.lang)))

    print(
        f"Listening for {args.seconds:.0f}s. Speak one sentence, "
        "then pause. Ctrl+C to stop."
    )
    try:
        with MicStream(args.input) as mic:
            mic.clear()
            while time.monotonic() < started + args.seconds:
                frame = mic.read(timeout=2.0)
                for event in segmenter.feed(frame, vad.probability(frame)):
                    show(event)
    except KeyboardInterrupt:
        pass
    for event in segmenter.flush():
        show(event)
    manager.unload_all()


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--lang",
        choices=LANGS,
        help="Language hint (default: settings)",
    )

    parser = argparse.ArgumentParser(description="Speech-to-text checks")
    sub = parser.add_subparsers(dest="command", required=True)
    files = sub.add_parser("files", parents=[common])
    files.add_argument(
        "paths",
        nargs="*",
        help="WAV files (default: data/recordings/utterance_*.wav)",
    )
    live = sub.add_parser("live", parents=[common])
    live.add_argument("--input", help="Input device index or part of its name")
    live.add_argument("--seconds", type=float, default=40.0)
    return parser


COMMANDS = {"files": cmd_files, "live": cmd_live}


def main() -> None:
    args = build_parser().parse_args()
    try:
        COMMANDS[args.command](args)
    except queue.Empty:
        print("Error: no audio frames arrived from the microphone (timeout).")
        sys.exit(1)
    except (RuntimeError, ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
