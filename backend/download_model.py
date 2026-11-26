"""Downloads the base model into the local Hugging Face cache."""

from huggingface_hub import snapshot_download

from app.core.config import get_settings


def main() -> None:
    settings = get_settings()
    print(f"Downloading model: {settings.base_model_name}")
    print("This is about 3 GB the first time. It is cached for later runs.\n")

    path = snapshot_download(
        repo_id=settings.base_model_name,
        token=settings.hf_token or None,
    )
    print(f"\nDone. Model files are stored in:\n{path}")


if __name__ == "__main__":
    main()