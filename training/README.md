# Training module

Everything for fine-tuning lives here. The web app never imports this folder.

## Folders

- `data/source/`  hand-written questions and answers (the only files you edit by hand)
- `data/*.jsonl`  generated train, validation and test sets (do not edit)
- `scripts/`      build_dataset.py, train_lora.py
- `configs/`      training settings
- `outputs/`      training runs: adapter, config, data copy, metrics (not committed)

## Steps

1. Build the dataset (any machine):  `python training/scripts/build_dataset.py`
2. Check the data (any machine):     `python training/scripts/train_lora.py --dry-run`
3. Train (cloud GPU, Phase 7):       `python training/scripts/train_lora.py`

## Honest status

- The current dataset is a small seed set of 60 hand-written examples (12 questions).
  It is enough to test the pipeline, not enough to prove that fine-tuning helps.
- No model has been trained yet. The app does not use a fine-tuned model.
- The test split is never used for training or validation.