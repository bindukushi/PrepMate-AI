# AI Interview Assistant

An AI-powered interview preparation platform for students. It generates technical
interview questions, evaluates answers with scores and feedback, tracks progress,
and answers questions from the user's own uploaded PDF notes using RAG.

> **Status:** Phase 1 complete (project structure). Under active development.
> The app does not yet use a fine-tuned model. This README will be updated
> honestly as each phase is finished.

## Planned tech stack

- **Frontend:** React, Vite, Tailwind CSS, Axios, Recharts
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy
- **Database:** SQLite (development), PostgreSQL (production)
- **AI:** Hugging Face Transformers, PEFT, TRL, PyTorch, LoRA/QLoRA
- **RAG:** Sentence Transformers, FAISS

## Project structure

- `backend/`  - FastAPI server, database, AI services, RAG pipeline
- `frontend/` - React dashboard
- `training/` - Fine-tuning dataset, training scripts, evaluation
- `docs/`     - Architecture diagram and screenshots

## Setup

Instructions will be added as each phase is completed.