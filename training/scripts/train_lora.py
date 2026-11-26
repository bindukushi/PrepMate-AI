"""Fine-tunes a base model with LoRA (or QLoRA) on the interview-evaluation dataset.

On a GPU machine (Phase 7):   python training/scripts/train_lora.py
On any machine, data check:   python training/scripts/train_lora.py --dry-run
"""

import argparse
import hashlib
import json
import platform
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "training" / "configs" / "lora_qwen2.5-1.5b.json"


def resolve(path_text: str) -> Path:
    path = Path(path_text)
    return path if path.is_absolute() else ROOT / path


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        raise SystemExit(f"File not found: {path}\nRun: python training/scripts/build_dataset.py")
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise SystemExit(f"{path.name}, line {line_number}: invalid JSON ({error})") from error
    return rows


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_text(text: str) -> str:
    """Avoids crashes when a Windows console cannot print some characters."""
    return text.encode("ascii", "replace").decode("ascii")


def render_text(tokenizer, row: dict) -> str:
    return tokenizer.apply_chat_template(row["prompt"] + row["completion"], tokenize=False)


def token_count(tokenizer, text: str) -> int:
    return len(tokenizer(text, add_special_tokens=False)["input_ids"])


def dry_run(config: dict, train_rows: list[dict], val_rows: list[dict]) -> int:
    from transformers import AutoTokenizer

    print(f"Base model: {config['base_model']} (downloading the tokenizer only)\n")
    tokenizer = AutoTokenizer.from_pretrained(config["base_model"])
    max_length = config["training"]["max_length"]

    too_long = 0
    for name, rows in (("train", train_rows), ("val", val_rows)):
        totals = [token_count(tokenizer, render_text(tokenizer, row)) for row in rows]
        targets = [token_count(tokenizer, row["completion"][0]["content"]) for row in rows]
        too_long += sum(1 for total in totals if total > max_length)
        print(
            f"{name:<6} {len(rows):>3} examples | "
            f"full length tokens: min {min(totals)}, mean {sum(totals) // len(totals)}, max {max(totals)} | "
            f"tokens the model learns to write (completion): mean {sum(targets) // len(targets)}"
        )

    print(f"\nmax_length in config: {max_length}")
    if too_long:
        print(f"PROBLEM: {too_long} example(s) are longer than max_length and would be cut off.")
        return 1
    print("OK: every example fits inside max_length.")

    sample = safe_text(render_text(tokenizer, train_rows[0]))
    print("\n--- What the model sees for one example (start) ---")
    print(sample[:700])
    print("\n--- (end of the same example) ---")
    print(sample[-450:])
    print("\nOnly the assistant part is used for the loss. The prompt part is context.")
    return 0


def library_versions() -> dict:
    from importlib import metadata

    versions = {}
    for name in ("torch", "transformers", "trl", "peft", "datasets", "accelerate", "bitsandbytes"):
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def train(config: dict, train_rows: list[dict], val_rows: list[dict]) -> int:
    import torch

    if not torch.cuda.is_available():
        print(
            "No NVIDIA GPU found. Run this script on a cloud GPU machine (Phase 7).\n"
            "To only check the data on this machine, add --dry-run."
        )
        return 1

    from datasets import Dataset
    from peft import LoraConfig, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import SFTConfig, SFTTrainer

    run_dir = resolve(config["output_root"]) / config["run_name"]
    if run_dir.exists() and any(run_dir.iterdir()):
        print(f"The folder {run_dir} already has files. Choose a new name with --run-name.")
        return 1
    run_dir.mkdir(parents=True, exist_ok=True)

    started = datetime.now(timezone.utc)
    started_clock = time.time()
    base_model = config["base_model"]
    use_qlora = bool(config["use_qlora"])
    t = config["training"]

    bf16_ok = torch.cuda.is_bf16_supported()
    compute_dtype = torch.bfloat16 if bf16_ok else torch.float16
    print(f"GPU: {torch.cuda.get_device_name(0)} | precision: {'bf16' if bf16_ok else 'fp16'} | QLoRA: {use_qlora}")

    tokenizer = AutoTokenizer.from_pretrained(base_model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    load_kwargs = {"device_map": {"": 0}}
    if use_qlora:
        load_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=compute_dtype,
        )
    try:
        model = AutoModelForCausalLM.from_pretrained(base_model, dtype=compute_dtype, **load_kwargs)
    except TypeError:  # older transformers versions call it torch_dtype
        model = AutoModelForCausalLM.from_pretrained(base_model, torch_dtype=compute_dtype, **load_kwargs)

    model.config.use_cache = False
    if use_qlora:
        model = prepare_model_for_kbit_training(model)
    else:
        model.enable_input_require_grads()

    lora_config = LoraConfig(
        r=config["lora"]["r"],
        lora_alpha=config["lora"]["alpha"],
        lora_dropout=config["lora"]["dropout"],
        target_modules=config["lora"]["target_modules"],
        bias="none",
        task_type="CAUSAL_LM",
    )

    def to_dataset(rows: list[dict]) -> Dataset:
        # Only prompt and completion are used. meta stays in the JSONL files for review.
        return Dataset.from_list([{"prompt": r["prompt"], "completion": r["completion"]} for r in rows])

    training_args = SFTConfig(
        output_dir=str(run_dir / "trainer_state"),
        num_train_epochs=t["num_train_epochs"],
        per_device_train_batch_size=t["per_device_train_batch_size"],
        per_device_eval_batch_size=t["per_device_eval_batch_size"],
        gradient_accumulation_steps=t["gradient_accumulation_steps"],
        learning_rate=t["learning_rate"],
        lr_scheduler_type=t["lr_scheduler_type"],
        warmup_ratio=t["warmup_ratio"],
        weight_decay=t["weight_decay"],
        max_length=t["max_length"],
        seed=t["seed"],
        bf16=bf16_ok,
        fp16=not bf16_ok,
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        completion_only_loss=True,
        eval_strategy="epoch",
        save_strategy="no",
        logging_steps=1,
        report_to="none",
    )

    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=to_dataset(train_rows),
        eval_dataset=to_dataset(val_rows),
        processing_class=tokenizer,
        peft_config=lora_config,
    )

    trainer.train()
    final_metrics = trainer.evaluate()

    adapter_dir = run_dir / "adapter"
    trainer.save_model(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))

    data_dir = run_dir / "data"
    data_dir.mkdir()
    train_path, val_path = resolve(config["train_file"]), resolve(config["val_file"])
    shutil.copy2(train_path, data_dir / "train.jsonl")
    shutil.copy2(val_path, data_dir / "val.jsonl")

    (run_dir / "train_log.json").write_text(
        json.dumps(trainer.state.log_history, indent=2), encoding="utf-8"
    )
    (run_dir / "eval_metrics.json").write_text(json.dumps(final_metrics, indent=2), encoding="utf-8")

    run_info = {
        "run_name": config["run_name"],
        "base_model": base_model,
        "use_qlora": use_qlora,
        "started_at_utc": started.isoformat(),
        "duration_seconds": round(time.time() - started_clock, 1),
        "datasets": {
            "train": {"file": config["train_file"], "examples": len(train_rows), "sha256": sha256_of(train_path)},
            "val": {"file": config["val_file"], "examples": len(val_rows), "sha256": sha256_of(val_path)},
        },
        "config": config,
        "libraries": library_versions(),
        "hardware": {"gpu": torch.cuda.get_device_name(0), "python": platform.python_version()},
        "final_validation_metrics": final_metrics,
        "note": "Validation loss alone does not show that the model evaluates better. Compare on the test set (Phase 10).",
    }
    (run_dir / "run_info.json").write_text(json.dumps(run_info, indent=2), encoding="utf-8")

    print(f"\nDone. Everything was saved in: {run_dir}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="LoRA fine-tuning for the interview evaluator")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="Path to the JSON config")
    parser.add_argument("--run-name", help="Overrides run_name from the config")
    parser.add_argument("--qlora", action="store_true", help="Use 4-bit QLoRA (needs bitsandbytes)")
    parser.add_argument("--dry-run", action="store_true", help="Check the data and token lengths, then stop")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    if args.run_name:
        config["run_name"] = args.run_name
    if args.qlora:
        config["use_qlora"] = True

    train_rows = read_jsonl(resolve(config["train_file"]))
    val_rows = read_jsonl(resolve(config["val_file"]))
    if not train_rows or not val_rows:
        raise SystemExit("The train or validation file is empty.")

    if args.dry_run:
        return dry_run(config, train_rows, val_rows)
    return train(config, train_rows, val_rows)


if __name__ == "__main__":
    raise SystemExit(main())