# 04 - Results Interpretation

## Lire les courbes
- `curve_target_vs_reproduced.png`: niveau global du fit.
- `curve_zoom_long_end_gt_10y.png`: comportement long terme.

## Lire les erreurs
- `error_absolute_by_maturity.png`: erreur en bp.
- `error_relative_by_maturity.png`: erreur en %.
- `validation_summary.csv`: synthèse par bucket.
- `curve_alignment_before_after.csv`: comparaison entre l'ancienne construction de courbe et la version corrigée.

## Mauvais fit >10 ans: lecture
- pente d'erreur montante avec maturité => biais structurel;
- oscillations rapides => problème interpolation/derivées;
- erreur monotone sans oscillation => manque d'information long end dans la calibration.

## Point important sur ce projet
Dans la version refactorée, il faut distinguer deux sujets:
- la qualité de la courbe d'entrée elle-même;
- la capacité du modèle à reproduire cette courbe.

Le rapport `outputs/reports/curve_alignment_fix_report.md` montre précisément la différence entre:
- l'ancienne construction, qui déformait l'axe des maturités;
- la construction corrigée, alignée sur des jours calendaires.

## Commenter les paramètres calibrés
- `a` trop bas: persistance forte des chocs.
- `sigma` trop haut: dispersion excessive.
Comparer leur ordre de grandeur au marché et à la stabilité du fit long terme.
