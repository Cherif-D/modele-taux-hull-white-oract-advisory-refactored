"""Validation de la capacite du modele a reproduire la courbe cible."""

from __future__ import annotations

import numpy as np
import pandas as pd
import QuantLib as ql

from src.utils import maturity_bucket


def compare_target_vs_simulated(
    curve_handle: ql.YieldTermStructureHandle,
    simulated_mean_curve: pd.DataFrame,
) -> pd.DataFrame:
    """Compare point par point la courbe moyenne simulee a la courbe cible."""

    rows = []
    curve = curve_handle.currentLink()
    for _, row in simulated_mean_curve.iterrows():
        t = float(row["maturity"])
        z_model = float(row["mean_zero_rate"])
        z_target = float(curve.zeroRate(t, ql.Continuous, ql.Annual).rate())
        rows.append(
            {
                "maturity": t,
                "target_zero": z_target,
                "simulated_zero": z_model,
                "abs_error_bp": abs(z_model - z_target) * 1e4,
                "rel_error_pct": abs((z_model - z_target) / (abs(z_target) + 1e-8)) * 100.0,
                "bucket": maturity_bucket(t),
            }
        )
    return pd.DataFrame(rows)


def validation_summary(errors_df: pd.DataFrame) -> pd.DataFrame:
    """Agrege les erreurs de reproduction par bucket et en global."""

    global_rmse = float(np.sqrt(np.mean(np.square(errors_df["abs_error_bp"].values))))
    grouped = errors_df.groupby("bucket", as_index=False).agg(
        rmse_bp=("abs_error_bp", lambda x: float(np.sqrt(np.mean(np.square(x))))),
        mae_bp=("abs_error_bp", "mean"),
        max_bp=("abs_error_bp", "max"),
        n=("abs_error_bp", "size"),
    )
    grouped.loc[len(grouped)] = ["global", global_rmse, errors_df["abs_error_bp"].mean(), errors_df["abs_error_bp"].max(), len(errors_df)]
    return grouped
