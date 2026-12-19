"""Point d'entree principal du pipeline Hull-White refactore.

Ce script orchestre toutes les etapes du projet : construction de courbe,
diagnostics, calibration, simulation, validation puis generation des
livrables finaux.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import QuantLib as ql

from src.calibration import calibrate_hull_white, load_swaption_vols
from src.curve_builder import build_zero_curve, load_zero_curve_csv
from src.curve_diagnostics import compute_curve_diagnostics, summarize_bucket_errors
from src.hw_theta import theta_grid
from src.plots import (
    plot_abs_rel_errors,
    plot_long_end_zoom,
    plot_short_rate_paths,
    plot_target_vs_reproduced,
    plot_theta,
    plot_zero_coupon_price_comparison,
    plot_zero_coupon_rate_comparison,
)
from src.reporting import build_final_report
from src.simulation import simulate_short_rate_paths
from src.utils import annualized_time_grid, load_config, save_dataframe, setup_logging
from src.validation import compare_target_vs_simulated, validation_summary


def _ql_date_from_str(date_str: str) -> ql.Date:
    """Convertit une date `jj/mm/aaaa` du YAML en `QuantLib.Date`."""

    d, m, y = [int(x) for x in date_str.split("/")]
    return ql.Date(d, m, y)


def _ensure_output_tree(root: str) -> dict[str, Path]:
    """Cree l'arborescence standard de sortie si elle n'existe pas deja."""

    root_path = Path(root)
    folders = {
        "root": root_path,
        "figures": root_path / "figures",
        "tables": root_path / "tables",
        "reports": root_path / "reports",
        "logs": root_path / "logs",
    }
    for p in folders.values():
        p.mkdir(parents=True, exist_ok=True)
    return folders


def _dates_from_times(eval_date: ql.Date, times: np.ndarray) -> list[str]:
    """Projette une grille de temps en annees vers des dates ISO lisibles."""

    return [(eval_date + int(round(float(t) * 365.0))).ISO() for t in times]


def main() -> None:
    """Execute la pipeline complete du projet.

    L'ordre des blocs suit volontairement l'ordre pedagogique dans lequel
    on explique le projet a un lecteur ou a un jury.
    """

    # 1) Charger la configuration et preparer les dossiers de sortie.
    # Les chemins du YAML sont relatifs a la racine du projet.
    os.chdir(Path(__file__).resolve().parent)
    config = load_config("config.yaml")
    out = _ensure_output_tree(config.get("outputs", {}).get("root", "outputs"))
    legacy_reports = Path("reports")
    legacy_reports.mkdir(parents=True, exist_ok=True)
    setup_logging(str(out["logs"] / "run.log"))

    # 2) Poser les conventions QuantLib communes a toute la pipeline.
    eval_date = _ql_date_from_str(config["evaluation_date"])
    calendar = ql.TARGET()
    day_count = ql.Actual365Fixed()

    # 3) Construire la courbe corrigee puis la variante legacy afin de
    # quantifier explicitement l'effet du bug historique de datation.
    zc_df = load_zero_curve_csv(config["curve"]["zc_rates_path"])
    curve_res = build_zero_curve(
        zc_df,
        eval_date=eval_date,
        day_count=day_count,
        calendar=calendar,
        interpolation=config["curve"].get("interpolation", "linear_zero"),
        date_generation=config["curve"].get("date_generation", "calendar_days"),
        allow_extrapolation=bool(config["curve"].get("extrapolation", True)),
    )
    legacy_curve_res = build_zero_curve(
        zc_df,
        eval_date=eval_date,
        day_count=day_count,
        calendar=calendar,
        interpolation=config["curve"].get("interpolation", "linear_zero"),
        date_generation="business_days",
        allow_extrapolation=bool(config["curve"].get("extrapolation", True)),
    )

    # 4) Mesurer l'alignement de la courbe au niveau des noeuds et par buckets.
    node_diag, dense_diag = compute_curve_diagnostics(
        curve_res.curve_handle,
        curve_res.zc_input,
        eval_date=curve_res.eval_date,
        day_count=curve_res.day_count,
        grid_max_years=float(config["curve"].get("max_years", 30.0)),
    )
    legacy_node_diag, _ = compute_curve_diagnostics(
        legacy_curve_res.curve_handle,
        legacy_curve_res.zc_input,
        eval_date=legacy_curve_res.eval_date,
        day_count=legacy_curve_res.day_count,
        grid_max_years=float(config["curve"].get("max_years", 30.0)),
    )
    curve_bucket = summarize_bucket_errors(node_diag)
    legacy_curve_bucket = summarize_bucket_errors(legacy_node_diag)
    curve_alignment = legacy_curve_bucket.merge(
        curve_bucket,
        on="bucket",
        suffixes=("_legacy_business_days", "_fixed_calendar_days"),
    )
    curve_alignment["rmse_improvement_bp"] = (
        curve_alignment["rmse_bp_legacy_business_days"] - curve_alignment["rmse_bp_fixed_calendar_days"]
    )
    curve_alignment["mae_improvement_bp"] = (
        curve_alignment["mae_bp_legacy_business_days"] - curve_alignment["mae_bp_fixed_calendar_days"]
    )

    # 5) Calibrer le modele Hull-White sur les swaptions du marche.
    swaption_df = load_swaption_vols(config["swaption"]["vols_path"])
    calib = calibrate_hull_white(
        curve_handle=curve_res.curve_handle,
        swaption_df=swaption_df,
        initial_a=float(config["model"]["initial_a"]),
        initial_sigma=float(config["model"]["initial_sigma"]),
    )

    # 6) Construire theta(t) puis simuler les trajectoires de taux courts.
    sim_cfg = config["simulation"]
    times = annualized_time_grid(float(sim_cfg["horizon_years"]), float(sim_cfg["dt_years"]))
    theta_df = theta_grid(curve_res.curve_handle, calib.a, calib.sigma, times)
    sim = simulate_short_rate_paths(
        curve_handle=curve_res.curve_handle,
        a=calib.a,
        sigma=calib.sigma,
        times=times,
        n_paths=int(sim_cfg["n_paths"]),
        seed=int(sim_cfg.get("seed", 42)),
    )

    # 7) Comparer la courbe moyenne simulee a la courbe cible d'entree.
    errors_df = compare_target_vs_simulated(curve_res.curve_handle, sim.mean_curve)
    val_summary = validation_summary(errors_df)
    sim_dates = _dates_from_times(eval_date, sim.times)
    comparison_times = sim.mean_curve["maturity"].to_numpy(dtype=float)
    comparison_dates = _dates_from_times(eval_date, comparison_times)
    market_zero_rates = np.array(
        [float(curve_res.curve_handle.zeroRate(t, ql.Continuous, ql.Annual).rate()) for t in comparison_times]
    )
    market_discounts = np.array([float(curve_res.curve_handle.discount(t)) for t in comparison_times])
    rate_comp = pd.DataFrame(
        {
            "Date": comparison_dates,
            "maturity": comparison_times,
            "market_zero_rate": market_zero_rates,
            "simulated_zero_rate": sim.mean_curve["mean_zero_rate"].to_numpy(dtype=float),
        }
    )
    rate_comp["abs_error_bp"] = np.abs(rate_comp["simulated_zero_rate"] - rate_comp["market_zero_rate"]) * 1e4
    price_comp = pd.DataFrame(
        {
            "Date": comparison_dates,
            "maturity": comparison_times,
            "market_discount": market_discounts,
            "simulated_discount": sim.mean_curve["mean_discount"].to_numpy(dtype=float),
        }
    )
    price_comp["abs_error"] = np.abs(price_comp["simulated_discount"] - price_comp["market_discount"])
    simulated_zero_rates_all = np.zeros_like(sim.discount_factors)
    positive_times = np.maximum(sim.times[1:], 1e-12)
    simulated_zero_rates_all[:, 1:] = -np.log(np.maximum(sim.discount_factors[:, 1:], 1e-12)) / positive_times

    # 8) Exporter les tables detaillees utiles pour audit, soutenance et debug.
    calib_table = pd.DataFrame([{"a": calib.a, "sigma": calib.sigma, "rmse_price": calib.rmse_price}])
    save_dataframe(calib_table, str(out["tables"] / "calibration_parameters.csv"))
    save_dataframe(calib.details, str(out["tables"] / "calibration_detailed_errors.csv"))
    save_dataframe(node_diag, str(out["tables"] / "curve_node_diagnostics.csv"))
    save_dataframe(legacy_node_diag, str(out["tables"] / "curve_node_diagnostics_legacy_business_days.csv"))
    save_dataframe(dense_diag, str(out["tables"] / "curve_dense_diagnostics.csv"))
    save_dataframe(curve_bucket, str(out["tables"] / "curve_bucket_errors.csv"))
    save_dataframe(legacy_curve_bucket, str(out["tables"] / "curve_bucket_errors_legacy_business_days.csv"))
    save_dataframe(curve_alignment, str(out["tables"] / "curve_alignment_before_after.csv"))
    save_dataframe(theta_df, str(out["tables"] / "theta_diagnostics.csv"))
    save_dataframe(sim.mean_curve, str(out["tables"] / "simulated_mean_curve.csv"))
    save_dataframe(errors_df, str(out["tables"] / "target_vs_reproduced_errors.csv"))
    save_dataframe(val_summary, str(out["tables"] / "validation_summary.csv"))

    stats = pd.DataFrame(
        {
            "maturity": sim.times,
            "mean_short_rate": sim.short_rates.mean(axis=0),
            "std_short_rate": sim.short_rates.std(axis=0),
            "p05": np.quantile(sim.short_rates, 0.05, axis=0),
            "p95": np.quantile(sim.short_rates, 0.95, axis=0),
        }
    )
    save_dataframe(stats, str(out["tables"] / "simulation_diagnostics.csv"))
    save_dataframe(rate_comp, str(out["tables"] / "market_vs_simulated_zero_coupon_rates.csv"))
    save_dataframe(price_comp, str(out["tables"] / "market_vs_simulated_zero_coupon_prices.csv"))

    # 9) Produire les figures de synthese les plus parlantes.
    plot_target_vs_reproduced(errors_df, str(out["figures"] / "curve_target_vs_reproduced.png"))
    plot_long_end_zoom(errors_df, str(out["figures"] / "curve_zoom_long_end_gt_10y.png"), threshold=10.0)
    plot_abs_rel_errors(
        errors_df,
        str(out["figures"] / "error_absolute_by_maturity.png"),
        str(out["figures"] / "error_relative_by_maturity.png"),
    )
    plot_theta(theta_df, str(out["figures"] / "theta_t.png"))
    plot_short_rate_paths(sim.times, sim.short_rates, str(out["figures"] / "short_rate_paths.png"), n_paths=35)
    plot_zero_coupon_rate_comparison(rate_comp, str(out["figures"] / "zero_coupon_rates_market_vs_simulation.png"))
    plot_zero_coupon_price_comparison(price_comp, str(out["figures"] / "zero_coupon_prices_market_vs_simulation.png"))

    # 10) Conserver aussi les exports legacy pour compatibilite avec l'ancien
    # format attendu dans `reports/`.
    legacy_mean_rates = rate_comp[["Date", "simulated_zero_rate"]].rename(
        columns={"simulated_zero_rate": "MeanZeroCoupon"}
    )
    legacy_mean_prices = price_comp[["Date", "simulated_discount"]].rename(
        columns={"simulated_discount": "MeanZeroCouponPrice"}
    )
    short_rates_by_date = pd.DataFrame(sim.short_rates.T, columns=[str(i) for i in range(sim.short_rates.shape[0])])
    short_rates_by_date.insert(0, "Date", sim_dates)
    short_rates_by_path = pd.DataFrame(sim.short_rates, columns=sim_dates)

    zero_prices_by_date = pd.DataFrame(
        sim.discount_factors.T, columns=[str(i) for i in range(sim.discount_factors.shape[0])]
    )
    zero_prices_by_date.insert(0, "Date", sim_dates)
    zero_rates_by_date = pd.DataFrame(
        simulated_zero_rates_all.T, columns=[str(i) for i in range(simulated_zero_rates_all.shape[0])]
    )
    zero_rates_by_date.insert(0, "Date", sim_dates)

    stats_legacy = pd.DataFrame(
        {
            "Date": sim_dates,
            "mean": sim.short_rates.mean(axis=0),
            "std": sim.short_rates.std(axis=0),
            "min": sim.short_rates.min(axis=0),
            "max": sim.short_rates.max(axis=0),
            "percentile_5": np.quantile(sim.short_rates, 0.05, axis=0),
            "percentile_95": np.quantile(sim.short_rates, 0.95, axis=0),
        }
    )

    calibration_report_legacy = {
        "calibrated_parameters": {"a": float(calib.a), "sigma": float(calib.sigma)},
        "minimized_rmse": float(calib.rmse_price),
        "calibration_details": calib.details.to_dict(orient="records"),
        "curve_reproduction_rmse_bp": float(val_summary.loc[val_summary["bucket"] == "global", "rmse_bp"].iloc[0]),
    }

    save_dataframe(legacy_mean_rates, str(legacy_reports / "mean_simulated_zero_coupon_rates.csv"))
    save_dataframe(legacy_mean_prices, str(legacy_reports / "mean_simulated_zero_coupon_prices.csv"))
    save_dataframe(rate_comp, str(legacy_reports / "market_vs_simulated_zero_coupon_rates.csv"))
    save_dataframe(price_comp, str(legacy_reports / "market_vs_simulated_zero_coupon_prices.csv"))
    save_dataframe(short_rates_by_date, str(legacy_reports / "simulated_short_rates.csv"))
    save_dataframe(short_rates_by_path, str(legacy_reports / "all_simulated_short_rates.csv"))
    save_dataframe(zero_prices_by_date, str(legacy_reports / "simulated_zero_coupon_prices.csv"))
    save_dataframe(zero_rates_by_date, str(legacy_reports / "simulated_zero_coupon_rates.csv"))
    save_dataframe(stats_legacy, str(legacy_reports / "simulated_rates_statistics.csv"))
    plot_zero_coupon_rate_comparison(rate_comp, str(legacy_reports / "zero_coupon_rates_curve_only.png"))
    plot_zero_coupon_price_comparison(price_comp, str(legacy_reports / "zero_coupon_prices_comparison.png"))
    with open(legacy_reports / "calibration_report.json", "w", encoding="utf-8") as f:
        json.dump(calibration_report_legacy, f, indent=4)

    # 11) Ecrire les messages de synthese qui resument les corrections clees.
    key_findings = [
        "La cause racine restante venait de la conversion maturite -> date en jours ouvres, qui deformait fortement l'echelle de temps de la courbe d'entree.",
        "Le schema historique utilisait aussi un pas annuel (dt=1), trop grossier pour la partie longue.",
        "Le calcul et l'usage de theta(t) n'etaient pas suffisamment verifies contre f(0,t), df/dt et la reproduction des ZC.",
        "La calibration des swaptions devait etre rendue compatible avec les taux negatifs via une convention shifted-lognormal.",
        "La nouvelle pipeline introduit des controles par bucket, dont un focus explicite long terme (>10 ans).",
    ]

    build_final_report(
        path=str(out["reports"] / "final_report.md"),
        calibration_table=calib_table,
        curve_bucket_table=curve_bucket,
        validation_bucket_table=val_summary,
        key_findings=key_findings,
        curve_alignment_table=curve_alignment,
    )

    # 12) Rediger un rapport focalise sur le correctif principal de la courbe.
    alignment_report = out["reports"] / "curve_alignment_fix_report.md"
    with open(alignment_report, "w", encoding="utf-8") as f:
        f.write("# Rapport de correction - Alignement de courbe\n\n")
        f.write("## Cause racine\n")
        f.write(
            "L'ancienne conversion des maturites utilisait `calendar.advance(..., Days)`, "
            "ce qui interprete les jours comme des jours ouvres. La maturite en annees du CSV "
            "etait donc etiree artificiellement, surtout sur le long terme.\n\n"
        )
        f.write("## Impact observe avant correction\n")
        f.write(legacy_curve_bucket.to_markdown(index=False))
        f.write("\n\n## Resultat apres correction\n")
        f.write(curve_bucket.to_markdown(index=False))
        f.write("\n\n## Comparatif avant / apres\n")
        f.write(curve_alignment.to_markdown(index=False))
        f.write("\n\n## Conclusion\n")
        f.write(
            "Le probleme de non-alignement venait principalement de la construction de courbe. "
            "Une fois la conversion en jours calendaires corrigee, la courbe d'entree est correctement "
            "alignee et la reproduction par le modele reste bonne.\n"
        )

    print("Pipeline execute avec succes. Sorties generees dans outputs/.")


if __name__ == "__main__":
    main()
