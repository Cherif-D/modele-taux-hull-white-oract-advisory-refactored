"""Tests de base pour la calibration Hull-White."""

import QuantLib as ql

from src.calibration import calibrate_hull_white, load_swaption_vols
from src.curve_builder import build_zero_curve, load_zero_curve_csv


def test_calibration_runs_and_returns_positive_params():
    """Verifie que la calibration aboutit et produit des parametres valides."""

    zc = load_zero_curve_csv("data/zc_rates.csv")
    curve = build_zero_curve(zc, ql.Date(29, 12, 2017), ql.Actual365Fixed(), ql.TARGET()).curve_handle
    sw = load_swaption_vols("data/swaption_vols.csv")
    res = calibrate_hull_white(curve, sw, initial_a=0.05, initial_sigma=0.01)
    assert res.a > 0
    assert res.sigma > 0
    assert res.rmse_price >= 0
