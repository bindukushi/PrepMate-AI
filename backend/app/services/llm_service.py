"""Loads the pretrained model (and, if enabled, the LoRA adapter) and generates text."""

import contextlib
import json
import logging
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from app.core.config import PROJECT_ROOT, Settings, get_settings

logger = logging.getLogger(__name__)

ADAPTER_WEIGHT_FILES = ("adapter_model.safetensors", "adapter_model.bin")


class ModelUnavailableError(RuntimeError):
    """Raised when the language model (or the requested adapter) cannot be loaded."""


@dataclass(frozen=True)
class AdapterCheck:
    requested: bool  # is USE_FINE_TUNED_MODEL turned on?
    status: str  # disabled | not_configured | missing | incomplete | mismatch | ready
    message: str
    directory: Path | None


def inspect_adapter(settings: Settings) -> AdapterCheck:
    """Looks at the adapter folder without loading anything heavy."""
    if not settings.use_fine_tuned_model:
        return AdapterCheck(False, "disabled", "USE_FINE_TUNED_MODEL is false.", None)

    raw_path = settings.adapter_path.strip()
    if not raw_path:
        return AdapterCheck(True, "not_configured", "ADAPTER_PATH is empty in .env.", None)

    directory = Path(raw_path)
    if not directory.is_absolute():
        directory = PROJECT_ROOT / directory

    if not directory.is_dir():
        return AdapterCheck(True, "missing", f"Adapter folder not found: {raw_path}", directory)

    config_file = directory / "adapter_config.json"
    has_weights = any((directory / name).is_file() for name in ADAPTER_WEIGHT_FILES)
    if not config_file.is_file() or not has_weights:
        return AdapterCheck(
            True,
            "incomplete",
            f"The folder {raw_path} needs adapter_config.json and adapter_model.safetensors.",
            directory,
        )

    try:
        trained_on = json.loads(config_file.read_text(encoding="utf-8")).get("base_model_name_or_path")
    except (OSError, json.JSONDecodeError):
        return AdapterCheck(True, "incomplete", "adapter_config.json cannot be read.", directory)

    if trained_on and trained_on != settings.base_model_name:
        return AdapterCheck(
            True,
            "mismatch",
            f"The adapter was trained on '{trained_on}' but BASE_MODEL_NAME is '{settings.base_model_name}'.",
            directory,
        )

    return AdapterCheck(True, "ready", "Adapter found.", directory)


class LLMService:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self.model_name: str = self._settings.base_model_name
        self._tokenizer = None
        self._model = None
        self._device: str | None = None
        self._adapter_loaded = False
        self._adapter_name = ""
        self._load_lock = threading.Lock()
        self._generate_lock = threading.Lock()

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    @property
    def device(self) -> str | None:
        return self._device

    @property
    def fine_tuned_requested(self) -> bool:
        return self._settings.use_fine_tuned_model

    @property
    def fine_tuned_active(self) -> bool:
        """True only when the LoRA adapter is really loaded in memory."""
        return self._adapter_loaded

    @property
    def adapter_status(self) -> str:
        if self._adapter_loaded:
            return "active"
        return inspect_adapter(self._settings).status

    def uses_adapter(self, use_adapter: bool) -> bool:
        """Would a call with use_adapter=... really run through the adapter?"""
        return use_adapter and self._adapter_loaded

    def model_label(self, use_adapter: bool) -> str:
        """A human-readable name of the model that handles a call. Saved with every answer."""
        if self.uses_adapter(use_adapter):
            return f"{self.model_name} + LoRA adapter ({self._adapter_name})"
        return self.model_name

    @staticmethod
    def _pick_dtype(torch, name: str, use_cuda: bool):
        options = {
            "float32": torch.float32,
            "bfloat16": torch.bfloat16,
            "float16": torch.float16,
        }
        if name in options:
            return options[name]
        return torch.float16 if use_cuda else torch.float32

    def load(self) -> None:
        """Load the tokenizer, the model and (if enabled) the adapter once."""
        if self._model is not None:
            return

        with self._load_lock:
            if self._model is not None:
                return

            check = inspect_adapter(self._settings)
            if check.requested and check.status != "ready":
                raise ModelUnavailableError(
                    "The fine-tuned model is turned on (USE_FINE_TUNED_MODEL=true) but cannot be used: "
                    f"{check.message} Fix ADAPTER_PATH in .env, or set USE_FINE_TUNED_MODEL=false "
                    "to use the pretrained model."
                )

            try:
                # Imported here so the server starts fast and tests stay light.
                import torch
                from transformers import AutoModelForCausalLM, AutoTokenizer

                settings = self._settings
                use_cuda = torch.cuda.is_available()
                dtype = self._pick_dtype(torch, settings.llm_dtype.lower(), use_cuda)
                token = settings.hf_token or None

                logger.info(
                    "Loading model %s (dtype=%s, cuda=%s). The first run downloads about 3 GB.",
                    self.model_name,
                    dtype,
                    use_cuda,
                )
                started = time.time()

                tokenizer = AutoTokenizer.from_pretrained(self.model_name, token=token)
                try:
                    # Newer transformers versions use "dtype".
                    model = AutoModelForCausalLM.from_pretrained(
                        self.model_name, dtype=dtype, token=token
                    )
                except TypeError:
                    # Older versions use "torch_dtype".
                    model = AutoModelForCausalLM.from_pretrained(
                        self.model_name, torch_dtype=dtype, token=token
                    )

                device = "cuda" if use_cuda else "cpu"
                model.to(device)

                adapter_loaded = False
                adapter_name = ""
                if check.status == "ready":
                    from peft import PeftModel

                    logger.info("Loading LoRA adapter from %s", check.directory)
                    model = PeftModel.from_pretrained(model, str(check.directory))
                    adapter_loaded = True
                    adapter_name = (
                        check.directory.parent.name
                        if check.directory.name == "adapter"
                        else check.directory.name
                    )

                model.eval()

                self._tokenizer = tokenizer
                self._model = model
                self._device = device
                self._adapter_loaded = adapter_loaded
                self._adapter_name = adapter_name
                logger.info(
                    "Model loaded in %.1f seconds (adapter loaded: %s)",
                    time.time() - started,
                    adapter_loaded,
                )
            except ImportError as error:
                logger.exception("A required library is missing")
                raise ModelUnavailableError(
                    f"A required library is missing: {error}. Run: pip install -r requirements-ai.txt"
                ) from error
            except Exception as error:  # noqa: BLE001
                logger.exception("Model loading failed")
                raise ModelUnavailableError(
                    f"Could not load model '{self.model_name}': {error}"
                ) from error

    @contextlib.contextmanager
    def _adapter_context(self, use_adapter: bool):
        """Runs the model with the adapter on or off. Does nothing if no adapter is loaded."""
        if self._adapter_loaded and not use_adapter:
            with self._model.disable_adapter():
                yield
        else:
            yield

    def generate(
        self,
        messages: list[dict],
        max_new_tokens: int = 300,
        temperature: float = 0.7,
        use_adapter: bool = True,
    ) -> str:
        """Generate a reply from a list of chat messages.

        use_adapter=False runs the plain base model even if an adapter is loaded.
        temperature 0 means no randomness (more repeatable).
        """
        self.load()

        with self._generate_lock:
            import torch

            prompt_text = self._tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            inputs = self._tokenizer([prompt_text], return_tensors="pt").to(self._device)

            generation_args = {"max_new_tokens": max_new_tokens}
            if temperature and temperature > 0:
                generation_args.update(do_sample=True, temperature=temperature, top_p=0.9)
            else:
                generation_args.update(do_sample=False)

            started = time.time()
            with torch.inference_mode(), self._adapter_context(use_adapter):
                output_ids = self._model.generate(**inputs, **generation_args)

            new_tokens = output_ids[0][inputs["input_ids"].shape[1]:]
            text = self._tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
            logger.info(
                "Generated %d tokens in %.1f seconds (adapter used: %s)",
                len(new_tokens),
                time.time() - started,
                self.uses_adapter(use_adapter),
            )
            return text


# One shared instance used by the whole app.
llm_service = LLMService()