# 05 - Limits And Extensions

## Limites du HW 1F
- structure de volatilité trop simple;
- dépendance à la qualité de `theta(t)`;
- calibration souvent centrée sur swaptions liquides, pas forcément long-end extrême.

## Limites numériques
- dérivée de `f(0,t)` sensible au lissage de courbe;
- extrapolation de courbe toujours risquée;
- discrétisation trop coarse dégrade le fit.

## Extensions possibles
- HW 2 facteurs;
- calibration multi-objectifs (prix + contraintes sur courbe reproduite);
- bootstrap courbe via instruments liquides;
- schémas quasi Monte Carlo;
- analyse de sensibilité systématique (day count, compounding, interpolation).
