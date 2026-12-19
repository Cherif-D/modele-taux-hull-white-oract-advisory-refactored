"""Outils de diagnostic pour comprendre la qualite d'une courbe construite."""

from __future__ import annotations

import numpy as np
import pandas as pd
import QuantLib as ql

from src.utils import maturity_bucket


def _zero_from_df(df: float, t: float) -> float:
    """Reconstruit un zero continu a partir d'un discount factor."""

    return -np.log(max(df, 1e-14)) / max(t, 1e-12)


def compute_curve_diagnostics(
    curve_handle: ql.YieldTermStructureHandle,
    input_df: pd.DataFrame,
    eval_date: ql.Date,
    day_count: ql.DayCounter,
    node_table: pd.DataFrame | None = None,
    grid_max_years: float = 30.0,
    grid_points: int = 300,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Produit un diagnostic aux noeuds et sur une grille dense.

    `node_diag` permet de verifier l'alignement exact des points d'entree.
    `dense_diag` sert a inspecter la forme globale zero/forward/discount.
    """

    curve = curve_handle.currentLink()

    node_rows = []
    if node_table is not None:
        iterator = node_table.to_dict(orient="records")
    else:
        iterator = input_df.rename(columns={"Maturity": "input_maturity", "Rate": "input_zero"}).to_dict(orient="records")

    for row in iterator:
        input_t = float(row["input_maturity"])
        actual_t = float(row.get("actual_time", input_t))
        z_in = float(row["input_zero"])
        df_curve = float(curve.discount(actual_t))
        z_curve = float(curve.zeroRate(actual_t, ql.Continuous, ql.Annual).rate())
        implied_z_from_df = _zero_from_df(df_curve, actual_t)
        node_rows.append(
            {
                "maturity": actual_t,
                "input_maturity": input_t,
                "input_zero": z_in,
                "curve_zero": z_curve,
                "discount": df_curve,
                "zero_from_discount": implied_z_from_df,
                "abs_error_bp": abs(z_curve - z_in) * 1e4,
                "bucket": maturity_bucket(input_t),
                "time_drift_days": (actual_t - input_t) * 365.0,
                "date_generation": row.get("date_generation", "unknown"),
                "node_date": row.get("node_date", ""),
            }
        )

    node_diag = pd.DataFrame(node_rows)

    grid = np.linspace(max(0.05, float(input_df["Maturity"].min())), grid_max_years, grid_points)
    dense_rows = []
    for t in grid:
        # Un pas tres fin sur le forward suffit a faire apparaitre la pente locale.
        z = float(curve.zeroRate(t, ql.Continuous, ql.Annual).rate())
        f = float(curve.forwardRate(t, t + 1e-4, ql.Continuous, ql.Annual).rate())
        df = float(curve.discount(t))
        dense_rows.append(
            {
                "maturity": t,
                "zero": z,
                "forward": f,
                "discount": df,
                "bucket": maturity_bucket(float(t)),
            }
        )
    dense_diag = pd.DataFrame(dense_rows)
    return node_diag, dense_diag


def summarize_bucket_errors(node_diag: pd.DataFrame) -> pd.DataFrame:
    """Agrege les erreurs par buckets de maturite pour une lecture rapide."""

    grouped = node_diag.groupby("bucket", as_index=False).agg(
        rmse_bp=("abs_error_bp", lambda x: float(np.sqrt(np.mean(np.square(x))))),
        mae_bp=("abs_error_bp", "mean"),
        max_bp=("abs_error_bp", "max"),
        n=("abs_error_bp", "size"),
    )
    return grouped
