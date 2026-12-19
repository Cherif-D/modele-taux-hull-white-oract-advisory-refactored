"""Simulation des trajectoires de taux courts sous Hull-White 1F."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import QuantLib as ql

from src.hw_theta import instantaneous_forward


@dataclass
class SimulationResult:
    """Contient les trajectoires simulees et les courbes moyennes derivees."""

    times: np.ndarray
    short_rates: np.ndarray
    discount_factors: np.ndarray
    mean_curve: pd.DataFrame


def alpha_hw(curve_handle: ql.YieldTermStructureHandle, a: float, sigma: float, t: float) -> float:
    """Calcule la composante deterministe alpha(t) du modele."""

    a_safe = max(a, 1e-8)
    f = instantaneous_forward(curve_handle, t)
    return f + (sigma * sigma / (2.0 * a_safe * a_safe)) * (1.0 - np.exp(-a_safe * t)) ** 2


def simulate_short_rate_paths(
    curve_handle: ql.YieldTermStructureHandle,
    a: float,
    sigma: float,
    times: np.ndarray,
    n_paths: int,
    seed: int = 42,
) -> SimulationResult:
    """Simule des trajectoires de taux courts puis reconstruit les discounts.

    On utilise la decomposition `r_t = x_t + alpha(t)` :
    `x_t` suit un OU gaussien et `alpha(t)` recolle la dynamique a la courbe.
    """

    rng = np.random.default_rng(seed)
    n_steps = len(times) - 1

    # `x` porte la partie stochastique centree, `r` le taux court complet.
    x = np.zeros((n_paths, n_steps + 1))
    r = np.zeros((n_paths, n_steps + 1))

    # Au temps initial, on ancre la simulation au voisinage du forward spot.
    r0 = instantaneous_forward(curve_handle, 1e-5)
    r[:, 0] = r0

    for i in range(1, n_steps + 1):
        dt = times[i] - times[i - 1]
        expa = np.exp(-a * dt)
        # Ecart-type exact du processus OU sur l'intervalle [t_i, t_{i+1}].
        std = sigma * np.sqrt((1.0 - np.exp(-2.0 * a * dt)) / (2.0 * max(a, 1e-8)))
        x[:, i] = expa * x[:, i - 1] + std * rng.normal(size=n_paths)
        alpha_t = alpha_hw(curve_handle, a, sigma, float(times[i]))
        r[:, i] = x[:, i] + alpha_t

    # On integre numeriquement le taux court pour obtenir les discounts.
    disc = np.ones_like(r)
    acc = np.zeros(n_paths)
    for i in range(n_steps):
        dt = times[i + 1] - times[i]
        acc += 0.5 * (r[:, i] + r[:, i + 1]) * dt
        disc[:, i + 1] = np.exp(-acc)

    mean_disc = disc.mean(axis=0)
    # Cette courbe moyenne servira ensuite a la validation contre la cible.
    mean_zero = -np.log(np.maximum(mean_disc[1:], 1e-12)) / np.maximum(times[1:], 1e-12)
    mean_curve = pd.DataFrame(
        {
            "maturity": times[1:],
            "mean_discount": mean_disc[1:],
            "mean_zero_rate": mean_zero,
        }
    )

    return SimulationResult(times=times, short_rates=r, discount_factors=disc, mean_curve=mean_curve)
