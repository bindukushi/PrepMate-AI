"""Confirms that the core libraries can be imported."""

from importlib import import_module

import pytest

MODULES = [
    "fastapi",
    "uvicorn",
    "pydantic",
    "pydantic_settings",
    "sqlalchemy",
    "jwt",
    "bcrypt",
    "dotenv",
    "torch",
    "transformers",
    "sentence_transformers",
    "faiss",
    "pypdf",
]


@pytest.mark.parametrize("module_name", MODULES)
def test_module_imports(module_name):
    assert import_module(module_name) is not None