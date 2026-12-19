# 03 - Code Walkthrough

## run_all.py
Orchestre tout le pipeline: config, courbe, diagnostics, calibration, theta, simulation, validation, reporting.

## Modules principaux
- `src/curve_builder.py`: lecture ZC + construction courbe QuantLib.
- `src/curve_diagnostics.py`: diagnostics nodaux et denses.
- `src/hw_theta.py`: `f(0,t)`, dérivée, `theta(t)`.
- `src/calibration.py`: calibration HW via `SwaptionHelper`.
- `src/simulation.py`: simulation de `r_t` et DFs.
- `src/validation.py`: comparaison courbe cible/reproduite.
- `src/plots.py`: figures.
- `src/reporting.py`: rapport final markdown.

## Où regarder en priorité
1. `run_all.py`
2. `curve_builder.py`
3. `hw_theta.py`
4. `simulation.py`
5. `validation.py`
