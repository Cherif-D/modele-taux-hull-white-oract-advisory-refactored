# Calibration Notes

- Calibration via `SwaptionHelper` + `JamshidianSwaptionEngine`.
- Instrumentation: tableau détaillé des écarts de prix.
- Point de vigilance: la calibration des swaptions ne contrôle pas à elle seule la cohérence de la courbe reproduite long terme.
- Vérification recommandée: bucket `>10Y` dans `validation_summary.csv`.
