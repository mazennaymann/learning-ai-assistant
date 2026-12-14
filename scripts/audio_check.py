import argparse
import queue
import sys
import time
from pathlib import Path

import numpy as np

from app.audio.devices import default_indices, list_devices
from app.audio.levels import meter, peak, rms, to_db
from app.audio.mic import MicStream
from app.audio.player import Player, make_tone
from app.audio.segmenter import UtteranceSegmenter
from app.audio.vad import VoiceActivityDetector
from app.audio.wav import load_wav, save_wav
from app.config import settings


def cmd_devices(args: argparse.Namespace) -> None:
    default_in, default_out = default_indices()
    print(f"{'idx':>3} {'in':>3} {'out':>4} {'rate':>7}  {'api':<26} name")
    for device in list_devices():
        tags = []
        if device.index == default_in:
            tags.append("DEFAULT INPUT")
        if device.index == default_out:
            tags.append("DEFAULT OUTPUT")
        suffix = f"  <- {', '.join(tags)}" if tags else ""
        print(
            f"{device.index:>3} {device.max_input:>3} {device.max_output:>4} "
            f"{device.default_rate:>7.0f}  {device.hostapi:<26} {device.name}{suffix}"
        )


def cmd_speaker(args: argparse.Namespace) -> None:
    rate = settings.audio_sample_rate
    player = Player(args.output)
    print("Playing a low beep (440 Hz) then a high beep (880 Hz)...")
    player.play(make_tone(440.0, 0.6, rate), rate)
    time.sleep(0.2)
    player.play(make_tone(880.0, 0.6, rate), rate)
    print("Did you hear two beeps? If not, try: --output <index or name part>")


def verdict(top: float) -> str:
    if top < 0.001:
        return (
            "NO SIGNAL: check Windows Settings > Privacy & security > Microphone "
            "(allow desktop apps), make sure the mic is not muted, or choose another --input."
        )
    if top < 0.05:
        return "VERY QUIET: raise the input level in Windows Sound settings or move closer."
    if top > 0.98:
        return "CLIPPING: lower the input level in Windows Sound settings."
    return "OK: the level is good."


def cmd_mic(args: argparse.Namespace) -> None:
    rate = settings.audio_sample_rate
    size = settings.audio_frame_samples
    total = int(args.seconds * rate / size)
    chunks: list[np.ndarray] = []
    print(f"Recording {args.seconds:.0f}s. Speak normally, for example count from 1 to 5.")
    with MicStream(args.input) as mic:
        mic.clear()
        for index in range(total):
            chunks.append(mic.read(timeout=2.0))
            if (index + 1) % 8 == 0:
                level = to_db(rms(np.concatenate(chunks[-8:])))
                print(f"{level:6.1f} dB |{meter(level)}|")
        dropped = mic.dropped_frames
        overflows = mic.overflows
    audio = np.concatenate(chunks)
    path = settings.recordings_dir / "mic_test.wav"
    save_wav(path, audio, rate)
    print(
        f"\npeak: {peak(audio):.3f} | average: {to_db(rms(audio)):.1f} dB | "
        f"dropped frames: {dropped} | overflows: {overflows}"
    )
    print(verdict(peak(audio)))
    print(f"saved: {path}")


def cmd_play(args: argparse.Namespace) -> None:
    path = Path(args.path) if args.path else settings.recordings_dir / "mic_test.wav"
    samples, rate = load_wav(path)
    print(f"Playing {path} ({len(samples) / rate:.1f}s)")
    Player(args.output).play(samples, rate)


def cmd_vad(args: argparse.Namespace) -> None:
    rate = settings.audio_sample_rate
    vad = VoiceActivityDetector()
    segmenter = UtteranceSegmenter.from_settings()
    started = time.monotonic()
    saved = 0
    ignored = 0

    def handle(event) -> None:
        nonlocal saved, ignored
        stamp = time.monotonic() - started
        if event.kind == "start":
            print(f"\n[{stamp:5.1f}s] speech started")
        elif event.kind == "discard":
            ignored += 1
            print(f"\n[{stamp:5.1f}s] ignored ({event.seconds:.2f}s, too short to be speech)")
        else:
            saved += 1
            path = settings.recordings_dir / f"utterance_{saved:02d}.wav"
            save_wav(path, event.audio, rate)
            print(f"\n[{stamp:5.1f}s] speech ended: {event.seconds:.2f}s -> {path}")

    print(f"Listening for {args.seconds:.0f}s. Speak, pause, speak again. Press Ctrl+C to stop.")
    deadline = started + args.seconds
    dropped = 0
    try:
        with MicStream(args.input) as mic:
            mic.clear()
            while time.monotonic() < deadline:
                frame = mic.read(timeout=2.0)
                probability = vad.probability(frame)
                level = to_db(rms(frame))
                state = "SPEECH " if segmenter.speaking else "silence"
                print(
                    f"\r{state} p={probability:4.2f} {level:6.1f} dB "
                    f"|{meter(level, 20)}|",
                    end="",
                    flush=True,
                )
                for event in segmenter.feed(frame, probability):
                    handle(event)
            dropped = mic.dropped_frames
    except KeyboardInterrupt:
        pass
    for event in segmenter.flush():
        handle(event)
    print(f"\n\nutterances saved: {saved} | ignored: {ignored} | dropped frames: {dropped}")


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--input", help="Input device index or part of its name")
    common.add_argument("--output", help="Output device index or part of its name")

    parser = argparse.ArgumentParser(description="Audio device and VAD checks")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("devices", parents=[common])
    sub.add_parser("speaker", parents=[common])
    mic = sub.add_parser("mic", parents=[common])
    mic.add_argument("--seconds", type=float, default=4.0)
    play = sub.add_parser("play", parents=[common])
    play.add_argument("path", nargs="?")
    vad = sub.add_parser("vad", parents=[common])
    vad.add_argument("--seconds", type=float, default=20.0)
    return parser


COMMANDS = {
    "devices": cmd_devices,
    "speaker": cmd_speaker,
    "mic": cmd_mic,
    "play": cmd_play,
    "vad": cmd_vad,
}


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
