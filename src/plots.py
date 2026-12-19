"""Generation des graphiques du projet.

Les figures sont volontairement simples : elles servent surtout a expliquer
les resultats lors d'une lecture rapide ou d'une soutenance.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd


def _save(fig, path: str) -> None:
    """Sauvegarde une figure en creant le dossier cible au besoin."""

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def plot_target_vs_reproduced(errors_df: pd.DataFrame, path: str) -> None:
    """Compare la courbe cible et la courbe moyenne reproduite."""

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(errors_df["maturity"], errors_df["target_zero"], label="Courbe cible")
    ax.plot(errors_df["maturity"], errors_df["simulated_zero"], label="Courbe reproduite")
    ax.set_xlabel("Maturite (annees)")
    ax.set_ylabel("Zero rate (continu)")
    ax.set_title("Courbe cible vs courbe reproduite")
    ax.grid(True)
    ax.legend()
    _save(fig, path)


def plot_long_end_zoom(errors_df: pd.DataFrame, path: str, threshold: float = 10.0) -> None:
    """Fait un zoom sur la zone longue, la plus sensible du projet."""

    sub = errors_df[errors_df["maturity"] >= threshold]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(sub["maturity"], sub["target_zero"], label="Cible >10Y")
    ax.plot(sub["maturity"], sub["simulated_zero"], label="Reproduite >10Y")
    ax.set_xlabel("Maturite (annees)")
    ax.set_ylabel("Zero rate (continu)")
    ax.set_title("Zoom long terme")
    ax.grid(True)
    ax.legend()
    _save(fig, path)


def plot_abs_rel_errors(errors_df: pd.DataFrame, abs_path: str, rel_path: str) -> None:
    """Trace les erreurs absolues et relatives sur deux figures distinctes."""

    fig1, ax1 = plt.subplots(figsize=(9, 5))
    ax1.plot(errors_df["maturity"], errors_df["abs_error_bp"])
    ax1.set_title("Erreur absolue par maturite (bp)")
    ax1.set_xlabel("Maturite (annees)")
    ax1.set_ylabel("Erreur (bp)")
    ax1.grid(True)
    _save(fig1, abs_path)

    fig2, ax2 = plt.subplots(figsize=(9, 5))
    ax2.plot(errors_df["maturity"], errors_df["rel_error_pct"])
    ax2.set_title("Erreur relative par maturite (%)")
    ax2.set_xlabel("Maturite (annees)")
    ax2.set_ylabel("Erreur (%)")
    ax2.grid(True)
    _save(fig2, rel_path)


def plot_theta(theta_df: pd.DataFrame, path: str) -> None:
    """Visualise la forme de theta(t) sur la grille de simulation."""

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(theta_df["time"], theta_df["theta"])
    ax.set_xlabel("t (annees)")
    ax.set_ylabel("theta(t)")
    ax.set_title("Fonction theta(t)")
    ax.grid(True)
    _save(fig, path)


def plot_short_rate_paths(times, short_rates, path: str, n_paths: int = 30) -> None:
    """Affiche un echantillon de trajectoires et leur moyenne."""

    fig, ax = plt.subplots(figsize=(9, 5))
    for i in range(min(n_paths, short_rates.shape[0])):
        ax.plot(times, short_rates[i], alpha=0.3, linewidth=0.8)
    ax.plot(times, short_rates.mean(axis=0), color="black", linewidth=1.8, label="Moyenne")
    ax.set_xlabel("Maturite (annees)")
    ax.set_ylabel("r_t")
    ax.set_title("Trajectoires simulees du taux court")
    ax.legend()
    ax.grid(True)
    _save(fig, path)


def plot_zero_coupon_rate_comparison(comp_df: pd.DataFrame, path: str) -> None:
    """Compare les taux zero-coupon du marche et ceux issus de la simulation."""

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(comp_df["maturity"], comp_df["market_zero_rate"], label="Taux ZC du marche", linestyle="--", color="red")
    ax.plot(comp_df["maturity"], comp_df["simulated_zero_rate"], label="Taux ZC simule moyen", color="blue")
    ax.set_xlabel("Maturite (annees)")
    ax.set_ylabel("Taux zero-coupon")
    ax.set_title("Courbes des taux zero-coupon : marche vs simulation")
    ax.grid(True)
    ax.legend()
    _save(fig, path)


def plot_zero_coupon_price_comparison(comp_df: pd.DataFrame, path: str) -> None:
    """Compare les prix zero-coupon du marche et ceux issus de la simulation."""

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(comp_df["maturity"], comp_df["market_discount"], label="Prix ZC du marche", linestyle="--", color="red")
    ax.plot(comp_df["maturity"], comp_df["simulated_discount"], label="Prix ZC simule moyen", color="blue")
    ax.set_xlabel("Maturite (annees)")
    ax.set_ylabel("Prix zero-coupon")
    ax.set_title("Prix zero-coupon : marche vs simulation")
    ax.grid(True)
    ax.legend()
    _save(fig, path)
