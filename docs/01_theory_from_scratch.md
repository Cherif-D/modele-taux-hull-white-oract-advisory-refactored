# 01 - Theory From Scratch

## Intuition
Le modèle de Hull-White décrit le taux court `r_t` avec une force de rappel vers un niveau cible variable dans le temps.

## Dynamique
`dr_t = (theta(t) - a r_t) dt + sigma dW_t`
- `a`: vitesse de retour à la moyenne.
- `sigma`: volatilité instantanée.
- `theta(t)`: drift déterministe choisi pour coller à la courbe initiale.

## Rôle économique des paramètres
- `a` élevé: chocs de taux absorbés plus vite.
- `sigma` élevé: dispersion des scénarios plus forte.
- `theta(t)` fixe le niveau de la structure initiale des taux.

## Lien avec la courbe initiale
Le modèle n'est cohérent avec la courbe de marché que si `theta(t)` est construit à partir de la courbe d'entrée, avec conventions cohérentes.

## Message clé
Un bon fit de swaptions ne garantit pas un bon fit de la courbe longue si la chaîne courbe/theta/simulation est incohérente.
