import numpy as np

_FLOOR_DB = -90.0


def rms(samples: np.ndarray) -> float:
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))


def peak(samples: np.ndarray) -> float:
    if samples.size == 0:
        return 0.0
    return float(np.max(np.abs(samples)))


def to_db(value: float) -> float:
    if value <= 0.0:
        return _FLOOR_DB
    return max(_FLOOR_DB, 20.0 * float(np.log10(value)))


def meter(db: float, width: int = 30, low_db: float = -60.0) -> str:
    fraction = (db - low_db) / (0.0 - low_db)
    filled = int(round(min(1.0, max(0.0, fraction)) * width))
    return "#" * filled + "-" * (width - filled)
