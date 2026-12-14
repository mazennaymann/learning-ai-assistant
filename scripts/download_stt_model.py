import argparse
from fnmatch import fnmatch

from huggingface_hub import HfApi, snapshot_download

from app.config import settings

PATTERNS = [
    "model.bin",
    "config.json",
    "tokenizer.json",
    "vocabulary.*",
    "preprocessor_config.json",
]


def wanted(name: str) -> bool:
    return any(fnmatch(name, pattern) for pattern in PATTERNS)


def dry_run() -> None:
    info = HfApi().model_info(settings.stt_repo, files_metadata=True)
    files = [
        (item.rfilename, item.size or 0)
        for item in info.siblings
        if wanted(item.rfilename)
    ]
    print(f"Repository: {settings.stt_repo}")
    for name, size in files:
        print(f"{name:<28} {size / 1024**2:8.1f} MB")
    print(f"{'total':<28} {sum(size for _, size in files) / 1024**2:8.1f} MB")
    print("Nothing was downloaded.")


def download() -> None:
    target = settings.stt_model_dir
    target.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {settings.stt_repo} -> {target}")
    snapshot_download(
        repo_id=settings.stt_repo,
        local_dir=str(target),
        allow_patterns=PATTERNS,
    )
    ready = (target / "model.bin").exists()
    size_mb = sum(
        file.stat().st_size
        for file in target.rglob("*")
        if file.is_file()
    ) / 1024**2
    print(
        f"Status: {'READY' if ready else 'INCOMPLETE'} | size: {size_mb:.0f} MB"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download the speech-to-text model"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List files and sizes without downloading",
    )
    args = parser.parse_args()
    if args.dry_run:
        dry_run()
    else:
        download()


if __name__ == "__main__":
    main()
