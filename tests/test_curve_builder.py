"""Tests sur la construction et le diagnostic de courbe."""

import QuantLib as ql

from src.curve_builder import build_zero_curve, load_zero_curve_csv
from src.curve_diagnostics import compute_curve_diagnostics


def test_curve_build_and_discount_monotonic():
    """Controle qu'une courbe construite reste economiquement coherente."""

    df = load_zero_curve_csv("data/zc_rates.csv")
    eval_date = ql.Date(29, 12, 2017)
    result = build_zero_curve(df, eval_date, ql.Actual365Fixed(), ql.TARGET())
    curve = result.curve_handle
    d1 = curve.discount(1.0)
    d10 = curve.discount(10.0)
    assert d1 > 0
    assert d10 > 0
    assert d10 < d1


def test_curve_matches_input_nodes_after_calendar_day_fix():
    """Verifie que le correctif `calendar_days` recolle aux noeuds d'entree."""

    df = load_zero_curve_csv("data/zc_rates.csv")
    eval_date = ql.Date(29, 12, 2017)
    result = build_zero_curve(df, eval_date, ql.Actual365Fixed(), ql.TARGET(), date_generation="calendar_days")
    node_diag, _ = compute_curve_diagnostics(
        result.curve_handle,
        result.zc_input,
        eval_date=result.eval_date,
        day_count=result.day_count,
    )
    assert float(node_diag["abs_error_bp"].max()) < 1.0
