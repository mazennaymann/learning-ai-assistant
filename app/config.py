from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    root: Path = ROOT
    models_dir: Path = ROOT / "models"
    data_dir: Path = ROOT / "data"
    ollama_host: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen2.5:0.5b"
    llm_keep_alive: str = "5m"
    llm_num_ctx: int = 4096
    llm_num_thread: int = 0
    idle_unload_seconds: int = 300
    max_loaded_ram_gb: float = 9.0
    translation_repo: str = "JustFrederik/nllb-200-distilled-600M-ct2-int8"
    translation_model_dir: Path = ROOT / "models" / "nllb-600m-ct2-int8"
    translation_threads: int = 0
    translation_beam_size: int = 2
    translation_max_length: int = 256
    translation_ram_gb: float = 1.3
    glossary_path: Path = ROOT / "data" / "glossary.json"
    context_path: Path = ROOT / "data" / "translation_context.json"
    context_max_pairs: int = 20
    chat_db_path: Path = ROOT / "data" / "chat.db"
    chat_history_chars: int = 4000
    chat_keep_last: int = 6
    chat_temperature: float = 0.7
    task_temperature: float = 0.2
    audio_sample_rate: int = 16000
    audio_frame_samples: int = 512
    audio_input_device: str | None = None
    audio_output_device: str | None = None
    recordings_dir: Path = ROOT / "data" / "recordings"
    vad_threshold: float = 0.5
    vad_start_ms: int = 96
    vad_end_silence_ms: int = 700
    vad_preroll_ms: int = 320
    vad_min_speech_ms: int = 256
    vad_max_utterance_ms: int = 30000
    stt_repo: str = "Systran/faster-whisper-base"
    stt_model_dir: Path = ROOT / "models" / "whisper-base"
    stt_threads: int = 0
    stt_beam_size: int = 1
    stt_language: str = "auto"
    stt_ram_gb: float = 0.6
    stt_min_audio_ms: int = 300
    stt_normalize: bool = True
    stt_no_speech_threshold: float = 0.6

settings = Settings()
