"""Fonctions utilitaires partagees dans tout le projet."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict

import numpy as np
import yaml


def setup_logging(log_file: str = "outputs/logs/run.log", level: int = logging.INFO) -> None:
    """Initialise un logging simple fichier + console."""

    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.FileHandler(log_file, mode="w", encoding="utf-8"), logging.StreamHandler()],
    )


def load_config(path: str = "config.yaml") -> Dict[str, Any]:
    """Charge le fichier YAML de configuration du projet."""

    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_dataframe(df, path: str) -> None:
    """Sauvegarde un DataFrame CSV en creant les dossiers parents si besoin."""

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)


def maturity_bucket(t: float) -> str:
    """Associe une maturite a un bucket de lecture metier."""

    if t <= 5.0:
        return "short_0_5Y"
    if t <= 10.0:
        return "mid_5_10Y"
    return "long_10Y_plus"


def annualized_time_grid(horizon_years: float, dt_years: float) -> np.ndarray:
    """Construit une grille reguliere en annees pour la simulation."""

    n = int(round(horizon_years / dt_years))
    if n <= 0:
        raise ValueError("horizon_years/dt_years must be positive")
    return np.linspace(0.0, n * dt_years, n + 1)
