"""Construction des rapports markdown de synthese."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def build_final_report(
    path: str,
    calibration_table: pd.DataFrame,
    curve_bucket_table: pd.DataFrame,
    validation_bucket_table: pd.DataFrame,
    key_findings: list[str],
    curve_alignment_table: pd.DataFrame | None = None,
) -> None:
    """Ecrit un rapport final lisible sans ouvrir le code.

    Ce document a vocation a resumer le resultat de la pipeline pour une
    revue rapide, un entretien ou une soutenance.
    """

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)

    with open(out, "w", encoding="utf-8") as f:
        f.write("# Rapport final\n\n")
        f.write("## Ce que fait le projet\n")
        f.write("Pipeline complet: courbe, diagnostics, theta, calibration HW, simulation, validation, figures, tables.\n\n")

        f.write("## Problemes detectes\n")
        for item in key_findings:
            f.write(f"- {item}\n")
        f.write("\n")

        f.write("## Parametres calibres\n\n")
        f.write(calibration_table.to_markdown(index=False))
        f.write("\n\n## Erreurs de courbe par bucket\n\n")
        f.write(curve_bucket_table.to_markdown(index=False))
        if curve_alignment_table is not None:
            f.write("\n\n## Avant / apres sur la construction de courbe\n\n")
            f.write(curve_alignment_table.to_markdown(index=False))
        f.write("\n\n## Erreurs de reproduction par bucket\n\n")
        f.write(validation_bucket_table.to_markdown(index=False))
        f.write("\n\n## Etat final\n")
        f.write("Le pipeline est executable via `python run_all.py`. Les sorties sont dans `outputs/`.\n")
