"""Tests sur les sorties de validation de la courbe reproduite."""

import numpy as np
import pandas as pd
import QuantLib as ql

from src.curve_builder import build_zero_curve, load_zero_curve_csv
from src.validation import compare_target_vs_simulated, validation_summary


def test_validation_outputs_expected_columns():
    """Verifie le schema minimal des tableaux de validation."""

    zc = load_zero_curve_csv("data/zc_rates.csv")
    curve = build_zero_curve(zc, ql.Date(29, 12, 2017), ql.Actual365Fixed(), ql.TARGET()).curve_handle
    sim = pd.DataFrame({"maturity": np.array([1.0, 2.0, 5.0]), "mean_zero_rate": np.array([0.0, 0.0, 0.0])})
    errors = compare_target_vs_simulated(curve, sim)
    summary = validation_summary(errors)
    assert {"maturity", "target_zero", "simulated_zero", "abs_error_bp", "bucket"}.issubset(errors.columns)
    assert "global" in set(summary["bucket"].astype(str))
