"""Tests sur le calcul de theta(t)."""

import numpy as np
import QuantLib as ql

from src.curve_builder import build_zero_curve, load_zero_curve_csv
from src.hw_theta import forward_derivative, theta_grid, theta_hw


def test_theta_is_finite_on_grid():
    """Theta doit rester numeriquement defini sur la grille testee."""

    df = load_zero_curve_csv("data/zc_rates.csv")
    curve = build_zero_curve(df, ql.Date(29, 12, 2017), ql.Actual365Fixed(), ql.TARGET()).curve_handle
    grid = np.linspace(0.0, 5.0, 21)
    out = theta_grid(curve, 0.05, 0.01, grid)
    assert out["theta"].notna().all()


def test_theta_has_no_spike_at_curve_nodes():
    """Aux noeuds de la courbe, theta ne doit pas dependre du pas de derivation.

    Avec une interpolation lineaire des zero rates, le forward saute aux noeuds :
    une difference centree y renverrait `saut / (2h)`. Les derivees a droite
    calculees avec deux pas differents doivent donc coincider.
    """

    df = load_zero_curve_csv("data/zc_rates.csv")
    curve = build_zero_curve(df, ql.Date(29, 12, 2017), ql.Actual365Fixed(), ql.TARGET()).curve_handle
    for t in [1.0, 2.0, 10.0, 12.0, 20.0]:
        d1 = forward_derivative(curve, t, h=1e-4)
        d2 = forward_derivative(curve, t, h=5e-5)
        assert abs(d1 - d2) < 1e-6
        assert abs(theta_hw(curve, 0.05, 0.01, t)) < 0.05
