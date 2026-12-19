"""Calcul de la fonction theta(t) pour Hull-White.

Ce module expose les ingredients de base pour relier la courbe initiale
au drift deterministe du modele.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import QuantLib as ql


def instantaneous_forward(curve_handle: ql.YieldTermStructureHandle, t: float, eps: float = 1e-5) -> float:
    """Approxime le forward instantane f(0, t) a partir de la courbe."""

    curve = curve_handle.currentLink()
    t0 = max(0.0, t)
    t1 = t0 + eps
    return float(curve.forwardRate(t0, t1, ql.Continuous, ql.Annual).rate())


def forward_derivative(curve_handle: ql.YieldTermStructureHandle, t: float, h: float = 1e-4) -> float:
    """Approxime la derivee temporelle du forward par differences finies a droite.

    Avec une interpolation lineaire des zero rates, f(0, t) est discontinu aux
    noeuds de la courbe. Une difference centree enjamberait ce saut et
    renverrait `saut / (2h)`, valeur qui depend arbitrairement de `h`. On
    utilise donc la derivee a droite, coherente avec `instantaneous_forward`
    qui evalue deja le forward a droite de `t`.
    """

    t0 = max(0.0, t)
    f0 = instantaneous_forward(curve_handle, t0)
    f1 = instantaneous_forward(curve_handle, t0 + h)
    return (f1 - f0) / h


def theta_hw(curve_handle: ql.YieldTermStructureHandle, a: float, sigma: float, t: float) -> float:
    """Evalue theta(t) dans la formule analytique Hull-White 1F."""

    f0t = instantaneous_forward(curve_handle, t)
    dfdt = forward_derivative(curve_handle, t)
    a_safe = max(a, 1e-8)
    return dfdt + a_safe * f0t + (sigma * sigma / (2.0 * a_safe)) * (1.0 - np.exp(-2.0 * a_safe * t))


def theta_grid(curve_handle: ql.YieldTermStructureHandle, a: float, sigma: float, times: np.ndarray) -> pd.DataFrame:
    """Construit une table lisible de diagnostics pour theta(t)."""

    rows = []
    for t in times:
        rows.append(
            {
                "time": float(t),
                "forward": instantaneous_forward(curve_handle, float(t)),
                "dforward_dt": forward_derivative(curve_handle, float(t)),
                "theta": theta_hw(curve_handle, a, sigma, float(t)),
            }
        )
    return pd.DataFrame(rows)
