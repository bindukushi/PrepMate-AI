"""Creates training-upload.zip: the small set of files needed on the cloud GPU machine.
It contains no secrets. The .env file is never included."""

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "training-upload.zip"

FILES = [
    "training/data/train.jsonl",
    "training/data/val.jsonl",
    "training/data/test.jsonl",
    "training/data/dataset_card.json",
    "training/configs/lora_qwen2.5-1.5b.json",
    "training/scripts/train_lora.py",
    "training/scripts/summarize_run.py",
    "training/scripts/smoke_test_adapter.py",
    "training/requirements-train.txt",
]


def main() -> int:
    missing = [name for name in FILES if not (ROOT / name).exists()]
    if missing:
        print("These files are missing:")
        for name in missing:
            print(f" - {name}")
        print("\nRun: python training/scripts/build_dataset.py   (and check the Phase 6 and 7 files)")
        return 1

    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in FILES:
            archive.write(ROOT / name, arcname=name)

    print(f"Created {OUTPUT.name} ({OUTPUT.stat().st_size / 1024:.0f} KB) with:")
    for name in FILES:
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())