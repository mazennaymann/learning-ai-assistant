import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from huggingface_hub import hf_hub_download, snapshot_download

from app.config import settings


SPM_FILE = "sentencepiece.bpe.model"
SPM_FALLBACK_REPO = "facebook/nllb-200-distilled-600M"


def main() -> None:
    target = settings.translation_model_dir
    target.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {settings.translation_repo} -> {target}")
    snapshot_download(
        repo_id=settings.translation_repo,
        local_dir=str(target),
        allow_patterns=[
            "model.bin",
            "config.json",
            "shared_vocabulary*",
            SPM_FILE,
        ],
    )
    if not (target / SPM_FILE).exists():
        hf_hub_download(
            repo_id=SPM_FALLBACK_REPO,
            filename=SPM_FILE,
            local_dir=str(target),
        )

    ready = (
        (target / "model.bin").exists()
        and (target / SPM_FILE).exists()
    )
    size_mb = sum(
        file.stat().st_size
        for file in target.rglob("*")
        if file.is_file()
    ) / 1024**2
    print(
        f"Status: {'READY' if ready else 'INCOMPLETE'} "
        f"| size: {size_mb:.0f} MB"
    )


if __name__ == "__main__":
    main()
