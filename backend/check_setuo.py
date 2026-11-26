"""Checks that all required libraries are installed and prints their versions."""

import sys
from importlib import import_module
from importlib.metadata import PackageNotFoundError, version

# (import name, pip package name)
REQUIRED = [
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("pydantic", "pydantic"),
    ("pydantic_settings", "pydantic-settings"),
    ("sqlalchemy", "sqlalchemy"),
    ("jwt", "PyJWT"),
    ("bcrypt", "bcrypt"),
    ("dotenv", "python-dotenv"),
    ("torch", "torch"),
    ("transformers", "transformers"),
    ("sentence_transformers", "sentence-transformers"),
    ("faiss", "faiss-cpu"),
    ("pypdf", "pypdf"),
]


def main() -> int:
    print(f"Python: {sys.version.split()[0]}")
    print("-" * 40)
    failed = []

    for import_name, pip_name in REQUIRED:
        try:
            import_module(import_name)
            try:
                pkg_version = version(pip_name)
            except PackageNotFoundError:
                pkg_version = "unknown version"
            print(f"OK       {pip_name:<24} {pkg_version}")
        except Exception as error:  # noqa: BLE001
            print(f"MISSING  {pip_name:<24} {error}")
            failed.append(pip_name)

    print("-" * 40)

    try:
        import torch

        if torch.cuda.is_available():
            print(f"GPU: available ({torch.cuda.get_device_name(0)})")
        else:
            print("GPU: not available (CPU only. This is fine for Phases 2-6).")
    except Exception:  # noqa: BLE001
        pass

    if failed:
        print(f"\nFAILED: {len(failed)} package(s) have problems: {', '.join(failed)}")
        return 1

    print("\nSUCCESS: all required libraries are installed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())