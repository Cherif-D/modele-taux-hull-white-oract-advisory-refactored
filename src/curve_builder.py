"""Construction de la courbe zero-coupon d'entree.

Le point delicat du projet se situe ici : convertir des maturites en annees
vers des dates QuantLib sans deformer l'echelle de temps.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

import pandas as pd
import QuantLib as ql


@dataclass
class CurveBuildResult:
    """Objet retour regroupant la courbe et les metadonnees de construction."""

    curve_handle: ql.YieldTermStructureHandle
    eval_date: ql.Date
    calendar: ql.Calendar
    day_count: ql.DayCounter
    zc_input: pd.DataFrame
    node_table: pd.DataFrame


def load_zero_curve_csv(path: str) -> pd.DataFrame:
    """Charge et valide le fichier de taux zero-coupon."""

    df = pd.read_csv(path)
    required = {"Maturity", "Rate"}
    if not required.issubset(df.columns):
        raise ValueError(f"Zero-curve file must contain columns {required}")
    df = df[["Maturity", "Rate"]].dropna().copy()
    df["Maturity"] = df["Maturity"].astype(float)
    df["Rate"] = df["Rate"].astype(float)
    df = df[df["Maturity"] > 0].sort_values("Maturity").reset_index(drop=True)
    if (df["Maturity"].diff().fillna(1.0) <= 0).any():
        raise ValueError("Maturities must be strictly increasing")
    return df


def _maturity_to_date(
    eval_date: ql.Date,
    calendar: ql.Calendar,
    maturity_years: float,
    date_generation: Literal["calendar_days", "business_days"],
) -> ql.Date:
    """Convertit une maturite en annees en date QuantLib.

    `calendar_days` preserve l'interpretation directe de la maturite.
    `business_days` reproduit l'ancien comportement pour comparaison.
    """

    days = max(1, int(round(maturity_years * 365.0)))
    if date_generation == "calendar_days":
        return eval_date + days
    if date_generation == "business_days":
        return calendar.advance(eval_date, ql.Period(days, ql.Days), ql.Following)
    raise ValueError(f"Unknown date generation mode: {date_generation}")


def build_zero_curve(
    zc_df: pd.DataFrame,
    eval_date: ql.Date,
    day_count: ql.DayCounter,
    calendar: ql.Calendar,
    interpolation: Literal["linear_zero", "loglinear_discount"] = "linear_zero",
    date_generation: Literal["calendar_days", "business_days"] = "calendar_days",
    allow_extrapolation: bool = True,
) -> CurveBuildResult:
    """Construit une courbe QuantLib a partir d'un CSV de zero rates.

    En plus du handle QuantLib, on renvoie une table de noeuds qui aide a
    verifier que la courbe utilise bien les temps attendus.
    """

    ql.Settings.instance().evaluationDate = eval_date
    dates = [eval_date] + [_maturity_to_date(eval_date, calendar, m, date_generation) for m in zc_df["Maturity"].tolist()]
    rates = [float(zc_df["Rate"].iloc[0])] + zc_df["Rate"].tolist()

    if interpolation == "linear_zero":
        curve = ql.ZeroCurve(dates, ql.DoubleVector(rates), day_count, calendar, ql.Linear())
    elif interpolation == "loglinear_discount":
        # Si l'on choisit une interpolation sur les discounts, on reconstruit
        # d'abord les prix compatibles avec les zero rates du CSV.
        discounts = [1.0] + [math.exp(-r * t) for t, r in zip(zc_df["Maturity"], zc_df["Rate"])]
        curve = ql.DiscountCurve(dates, ql.DoubleVector(discounts), day_count, calendar)
    else:
        raise ValueError(f"Unknown interpolation: {interpolation}")

    if allow_extrapolation:
        curve.enableExtrapolation()

    node_table = pd.DataFrame(
        {
            "input_maturity": zc_df["Maturity"].astype(float),
            "node_date": [d.ISO() for d in dates[1:]],
            "actual_time": [float(day_count.yearFraction(eval_date, d)) for d in dates[1:]],
            "input_zero": zc_df["Rate"].astype(float),
            "date_generation": date_generation,
        }
    )

    return CurveBuildResult(
        curve_handle=ql.YieldTermStructureHandle(curve),
        eval_date=eval_date,
        calendar=calendar,
        day_count=day_count,
        zc_input=zc_df,
        node_table=node_table,
    )
