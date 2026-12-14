from dataclasses import dataclass

import sounddevice as sd


@dataclass(frozen=True)
class AudioDevice:
    index: int
    name: str
    hostapi: str
    max_input: int
    max_output: int
    default_rate: float


def list_devices() -> list[AudioDevice]:
    hostapis = sd.query_hostapis()
    devices = []
    for index, info in enumerate(sd.query_devices()):
        devices.append(
            AudioDevice(
                index=index,
                name=info["name"],
                hostapi=hostapis[info["hostapi"]]["name"],
                max_input=int(info["max_input_channels"]),
                max_output=int(info["max_output_channels"]),
                default_rate=float(info["default_samplerate"]),
            )
        )
    return devices


def default_indices() -> tuple[int | None, int | None]:
    api = sd.query_hostapis(sd.default.hostapi)
    default_in = int(api["default_input_device"])
    default_out = int(api["default_output_device"])
    return (default_in if default_in >= 0 else None, default_out if default_out >= 0 else None)


def resolve_device(spec: str | int | None, devices: list[AudioDevice], kind: str) -> int | None:
    if kind not in {"input", "output"}:
        raise ValueError("kind must be 'input' or 'output'")
    if spec is None or str(spec).strip() == "":
        return None
    usable = [d for d in devices if (d.max_input if kind == "input" else d.max_output) > 0]
    text = str(spec).strip()
    if text.isdigit():
        index = int(text)
        if any(d.index == index for d in usable):
            return index
        raise ValueError(f"Device {index} is not an available {kind} device")
    matches = [d for d in usable if text.lower() in d.name.lower()]
    if not matches:
        raise ValueError(f"No {kind} device matches '{text}'")
    return matches[0].index
