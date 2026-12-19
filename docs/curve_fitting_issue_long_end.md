# Curve Fitting Issue Long End (>10Y)

## Diagnostic détaillé
Le mauvais fit observé au-delà de 10 ans provient d'un effet combiné:
1. pas de simulation trop grossier (`dt=1` historiquement), créant un biais d'intégration;
2. construction de courbe et conversion de maturités avec arrondis pouvant déformer la géométrie long terme;
3. absence de diagnostics systématiques par bucket de maturité;
4. chaîne courbe -> `theta(t)` -> simulation insuffisamment contrôlée.

## Cause racine confirmée
Le point le plus bloquant dans l'ancienne version était la conversion `maturite -> date` en jours ouvrés via `calendar.advance(..., Days)`.
En pratique, les maturités du CSV étaient interprétées comme un nombre de jours ouvrés, et non comme un nombre de jours calendaires.
Conséquence:
- la courbe QuantLib construite n'était pas alignée sur les maturités du CSV;
- l'erreur grossissait avec la maturité;
- la partie longue paraissait mal fitée alors qu'une partie du problème venait déjà de la courbe d'entrée.

## Tests menés
- comparaison erreur absolue/relative par maturité;
- zoom spécifique >10 ans;
- synthèse RMSE/MAE par buckets 0-5Y, 5-10Y, >10Y;
- vérification de cohérence `zero` vs `discount` vs `forward`.

## Corrections retenues
- pipeline modulaire avec conventions explicites;
- calcul robuste de `theta(t)`;
- schéma de simulation plus stable (OU exact + composante déterministe);
- conversion des maturités en jours calendaires pour reconstruire une échelle de temps cohérente;
- validation systématique par bucket long terme.

## Corrections non retenues
- passage immédiat à un modèle 2 facteurs: reporté pour garder une base pédagogique claire.
- sur-paramétrisation ad hoc de la courbe: évité pour préserver l'interprétabilité.

## Enseignements
Un fit long-end solide nécessite la cohérence de bout en bout, pas seulement une calibration locale de paramètres.
Il faut d'abord s'assurer que la courbe d'entrée est elle-même correctement alignée avant de conclure qu'un défaut vient du modèle de Hull-White.
