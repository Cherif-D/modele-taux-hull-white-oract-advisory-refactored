"""Briques minimales autour du modele Hull-White QuantLib."""

from __future__ import annotations

from dataclasses import dataclass

import QuantLib as ql


@dataclass
class HullWhiteSpec:
    """Jeu de parametres du modele Hull-White."""

    a: float
    sigma: float


def build_hw_model(curve_handle: ql.YieldTermStructureHandle, a: float, sigma: float) -> ql.HullWhite:
    """Construit un modele Hull-White apres verifications elementaires."""

    if a <= 0 or sigma <= 0:
        raise ValueError("Hull-White parameters must be positive")
    return ql.HullWhite(curve_handle, a, sigma)


def hw_zero_bond_price(model: ql.HullWhite, t: float, T: float, r_t: float) -> float:
    """Calcule le prix du zero-coupon P(t, T) selon le modele."""

    if T < t:
        raise ValueError("Require T >= t")
    return float(model.discountBond(t, T, r_t))
