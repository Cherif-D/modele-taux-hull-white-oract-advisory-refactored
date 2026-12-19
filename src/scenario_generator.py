"""Helpers pour transformer les simulations en tableaux lisibles."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.simulation import SimulationResult


def short_rate_trajectories_to_frame(sim: SimulationResult, max_paths: int = 200) -> pd.DataFrame:
    """Reformate un sous-ensemble de trajectoires en table."""

    n = min(max_paths, sim.short_rates.shape[0])
    df = pd.DataFrame(sim.short_rates[:n, :].T)
    df.insert(0, "maturity", sim.times)
    return df


def aggregate_scenarios(sim: SimulationResult) -> pd.DataFrame:
    """Calcule des statistiques descriptives simples sur les trajectoires."""

    rates = sim.short_rates
    return pd.DataFrame(
        {
            "maturity": sim.times,
            "mean": rates.mean(axis=0),
            "std": rates.std(axis=0),
            "p05": np.quantile(rates, 0.05, axis=0),
            "p95": np.quantile(rates, 0.95, axis=0),
        }
    )
