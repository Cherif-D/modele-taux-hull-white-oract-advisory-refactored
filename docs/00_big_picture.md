# 00 - Big Picture

## Vue d'ensemble
Le projet prend une courbe zéro-coupon et une surface de volatilités de swaptions, calibre un modèle de Hull-White 1 facteur, simule des trajectoires de taux courts, puis vérifie la capacité à reproduire la courbe cible.

## Pipeline
1. Charger la configuration et les données de marché.
2. Construire la courbe des taux (avec conventions explicites).
3. Diagnostiquer la cohérence zero/forward/discount.
4. Calibrer `a` et `sigma` sur swaptions.
5. Calculer `theta(t)` à partir de la courbe.
6. Simuler les taux courts.
7. Reconstruire la courbe moyenne simulée.
8. Comparer cible vs reproduite (global + buckets, dont >10 ans).
9. Produire tableaux, figures, rapport.

## Utilité
- Technique: fiabiliser la chaîne courbe -> calibration -> simulation.
- Métier: produire des scénarios de taux défendables.
- Pédagogique: fournir un support clair pour oral/entretien.

## Résumé simple
On force le modèle à être cohérent avec la courbe de départ, puis on mesure précisément où il échoue encore, surtout sur la partie longue de la courbe.

## Résumé quant
Sous mesure risque-neutre, le modèle HW 1F est calibré sur swaptions, avec `theta(t)` déduit de `f(0,t)` et sa dérivée, puis validé via erreur de reproduction des zero rates et discount factors par maturité.
