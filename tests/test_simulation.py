"""Tests sur la simulation des taux courts."""

import numpy as np
import QuantLib as ql

from src.curve_builder import build_zero_curve, load_zero_curve_csv
from src.simulation import simulate_short_rate_paths


def test_simulation_shapes_and_discount_start():
    """Controle les dimensions de sortie et la condition initiale des discounts."""

    zc = load_zero_curve_csv("data/zc_rates.csv")
    curve = build_zero_curve(zc, ql.Date(29, 12, 2017), ql.Actual365Fixed(), ql.TARGET()).curve_handle
    times = np.linspace(0.0, 2.0, 9)
    out = simulate_short_rate_paths(curve, 0.05, 0.01, times, n_paths=200, seed=1)
    assert out.short_rates.shape == (200, len(times))
    assert out.discount_factors.shape == (200, len(times))
    assert np.allclose(out.discount_factors[:, 0], 1.0)


def test_mean_discount_matches_initial_curve():
    """Sous Hull-White, E[exp(-int r)] doit redonner P(0, T) a l'erreur Monte Carlo pres."""

    zc = load_zero_curve_csv("data/zc_rates.csv")
    curve = build_zero_curve(zc, ql.Date(29, 12, 2017), ql.Actual365Fixed(), ql.TARGET()).curve_handle
    times = np.linspace(0.0, 10.0, 41)
    out = simulate_short_rate_paths(curve, 0.05, 0.01, times, n_paths=4000, seed=7)
    n = out.discount_factors.shape[0]
    for i in [4, 20, 40]:
        mc_mean = out.discount_factors[:, i].mean()
        std_err = out.discount_factors[:, i].std() / np.sqrt(n)
        assert abs(mc_mean - curve.discount(float(times[i]))) < 4.0 * std_err + 1e-4
