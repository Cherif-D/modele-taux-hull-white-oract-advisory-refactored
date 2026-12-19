"""Calibration du modele Hull-White 1 facteur sur une grille de swaptions."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import QuantLib as ql


@dataclass
class CalibrationResult:
    """Conteneur standardise pour les sorties de calibration."""

    a: float
    sigma: float
    rmse_price: float
    details: pd.DataFrame
    model: ql.HullWhite


def load_swaption_vols(path: str) -> pd.DataFrame:
    """Charge le fichier CSV de swaptions et normalise ses colonnes utiles."""

    df = pd.read_csv(path)
    req = {"Expiry", "Tenor", "Vol"}
    if not req.issubset(df.columns):
        raise ValueError(f"Swaption file must contain {req}")
    df = df.copy()
    df["ExpiryYears"] = df["Expiry"].astype(str).str.replace("Y", "", regex=False).astype(float)
    df["TenorYears"] = df["Tenor"].astype(str).str.replace("Y", "", regex=False).astype(float)
    df["Vol"] = df["Vol"].astype(float)
    return df


def calibrate_hull_white(
    curve_handle: ql.YieldTermStructureHandle,
    swaption_df: pd.DataFrame,
    fixed_leg_tenor: ql.Period = ql.Period(1, ql.Years),
    fixed_day_count: ql.DayCounter = ql.Thirty360(ql.Thirty360.BondBasis),
    float_index: ql.IborIndex | None = None,
    initial_a: float = 0.05,
    initial_sigma: float = 0.01,
) -> CalibrationResult:
    """Calibre le modele de Hull-White sur des swaptions ATM.

    La fonction renvoie les parametres calibres et un tableau detaille des
    erreurs, ce qui facilite l'audit du resultat.
    """

    if float_index is None:
        float_index = ql.Euribor6M(curve_handle)

    model = ql.HullWhite(curve_handle, initial_a, initial_sigma)
    engine = ql.JamshidianSwaptionEngine(model)

    # En environnement de taux negatifs, un shift minimal est necessaire pour
    # que la convention shifted-lognormal reste numeriquement stable.
    sample_times = sorted(
        {
            float(x)
            for x in pd.concat(
                [
                    swaption_df["ExpiryYears"],
                    swaption_df["TenorYears"],
                    swaption_df["ExpiryYears"] + swaption_df["TenorYears"],
                ],
                axis=0,
            ).tolist()
            if float(x) > 0.0
        }
    )
    sample_zeros = [float(curve_handle.zeroRate(t, ql.Continuous, ql.Annual).rate()) for t in sample_times]
    min_zero = min(sample_zeros) if sample_zeros else 0.0
    shift = max(0.0, -min_zero + 0.01)

    helpers: list[ql.SwaptionHelper] = []
    valid_rows: list[pd.Series] = []
    for _, row in swaption_df.iterrows():
        vol = float(row["Vol"])
        if vol <= 0:
            continue
        expiry = ql.Period(int(row["ExpiryYears"]), ql.Years)
        tenor = ql.Period(int(row["TenorYears"]), ql.Years)
        helper = ql.SwaptionHelper(
            expiry,
            tenor,
            ql.QuoteHandle(ql.SimpleQuote(vol)),
            float_index,
            fixed_leg_tenor,
            fixed_day_count,
            float_index.dayCounter(),
            curve_handle,
            ql.BlackCalibrationHelper.RelativePriceError,
            ql.nullDouble(),
            1.0,
            ql.ShiftedLognormal,
            shift,
        )
        helper.setPricingEngine(engine)
        helpers.append(helper)
        valid_rows.append(row)

    if not helpers:
        raise ValueError("No valid swaption helpers available for calibration")

    method = ql.LevenbergMarquardt(1.0e-8, 1.0e-8, 1.0e-8)
    end_criteria = ql.EndCriteria(2000, 500, 1e-8, 1e-8, 1e-8)
    model.calibrate(helpers, method, end_criteria)

    a, sigma = [float(x) for x in model.params()]

    rows = []
    sq = []
    for helper, row in zip(helpers, valid_rows):
        market_price = float(helper.marketValue())
        model_price = float(helper.modelValue())
        market_vol = float(row["Vol"])
        rows.append(
            {
                "expiry_years": float(row["ExpiryYears"]),
                "tenor_years": float(row["TenorYears"]),
                "market_vol": market_vol,
                "shift": shift,
                "model_price": model_price,
                "market_price": market_price,
                "price_error": model_price - market_price,
                "abs_price_error": abs(model_price - market_price),
            }
        )
        sq.append((model_price - market_price) ** 2)

    details = pd.DataFrame(rows)
    rmse = float(np.sqrt(np.mean(sq)))
    return CalibrationResult(a=a, sigma=sigma, rmse_price=rmse, details=details, model=model)
