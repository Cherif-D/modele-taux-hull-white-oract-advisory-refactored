"""Configuration commune des tests : execution depuis la racine du projet."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _run_from_project_root(monkeypatch):
    """Les tests lisent `data/...` en relatif : on se place a la racine."""

    monkeypatch.chdir(ROOT)
