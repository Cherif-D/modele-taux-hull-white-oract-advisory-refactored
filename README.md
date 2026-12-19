# Modèle de taux Hull-White 1 facteur — calibration et génération de scénarios

Pipeline Python/QuantLib qui construit une courbe zéro-coupon, calibre un modèle de
Hull-White 1 facteur sur une grille de swaptions, calcule `theta(t)`, simule des
trajectoires de taux courts par Monte Carlo et vérifie que la courbe moyenne simulée
reproduit la courbe initiale.

## Contexte

Projet réalisé pendant mon stage chez Oract Advisory, sur la génération de scénarios
économiques de taux. Le code a ensuite été restructuré en pipeline modulaire et testé.
Un point central du travail a été le diagnostic d'un mauvais ajustement de la partie
longue de la courbe (> 10 ans), dont la cause principale se trouvait dans la construction
de la courbe d'entrée (voir [Résultats](#résultats)).

Données d'entrée (`data/`) : une courbe de taux zéro-coupon (maturités 0,25 à 30 ans) et
une grille de 154 volatilités de swaptions (11 expiries × 14 tenors), à la date
d'évaluation du 29/12/2017. Conventions : calendrier TARGET, base Actual/365 Fixed,
index Euribor 6M.

## Méthode

**Dynamique du taux court** (sous la probabilité risque-neutre) :

$$dr_t = \big(\theta(t) - a\,r_t\big)\,dt + \sigma\,dW_t$$

`a` : vitesse de retour à la moyenne, `sigma` : volatilité, `theta(t)` : drift déterministe
qui ajuste le modèle à la courbe initiale.

**1. Courbe zéro-coupon** (`src/curve_builder.py`) — courbe QuantLib `ZeroCurve`,
interpolation linéaire des taux zéro, extrapolation activée. Chaque maturité `T` (en années)
est convertie en date par `date_évaluation + round(365·T)` jours **calendaires**.

**2. Calibration de `a` et `sigma`** (`src/calibration.py`) — `SwaptionHelper` QuantLib
sur les swaptions de la grille, pricing par `JamshidianSwaptionEngine`, optimisation
Levenberg-Marquardt sur l'erreur de prix relative. Les volatilités sont traitées en
convention *shifted lognormal* ; le shift vaut `max(0, -min(taux zéro) + 1 %)` pour rester
défini en taux négatifs.

**3. `theta(t)`** (`src/hw_theta.py`) — à partir du forward instantané `f(0,t)` de la courbe :

$$\theta(t) = \frac{\partial f(0,t)}{\partial t} + a\,f(0,t) + \frac{\sigma^2}{2a}\left(1 - e^{-2at}\right)$$

La dérivée de `f(0,t)` est calculée par différence finie à droite (le forward d'une courbe
à zéros linéaires est discontinu aux nœuds).

**4. Simulation Monte Carlo** (`src/simulation.py`) — décomposition `r_t = x_t + alpha(t)` :

$$\alpha(t) = f(0,t) + \frac{\sigma^2}{2a^2}\left(1 - e^{-at}\right)^2$$

$$x_{t+\Delta} = e^{-a\Delta}\,x_t + \sigma\sqrt{\frac{1 - e^{-2a\Delta}}{2a}}\;Z,\qquad Z \sim \mathcal{N}(0,1),\quad x_0 = 0$$

Le processus d'Ornstein-Uhlenbeck `x_t` est simulé avec sa loi de transition exacte. Les
facteurs d'actualisation `D(T) = exp(-∫ r_s ds)` sont obtenus par la méthode des trapèzes.
Paramètres (`config.yaml`) : 4 000 trajectoires, pas de 0,25 an, horizon 30 ans, graine 42.

**5. Validation** (`src/validation.py`, `src/curve_diagnostics.py`) — taux zéro moyen simulé
`-ln(E[D(T)]) / T` comparé au taux zéro de la courbe initiale, erreurs en points de base
par bucket de maturité (0–5 ans, 5–10 ans, > 10 ans).

## Résultats

Chiffres issus de `python run_all.py` avec les données et la configuration du dépôt.

**Construction de la courbe — erreur aux nœuds d'entrée (pb)**

| Bucket | Ancienne conversion (jours ouvrés) RMSE | Conversion corrigée (jours calendaires) RMSE |
|:--|--:|--:|
| 0–5 ans | 12,1 | 0,003 |
| 5–10 ans | 34,5 | < 1e-10 |
| > 10 ans | 28,0 | < 1e-10 |

L'ancienne version convertissait les maturités avec `calendar.advance(..., Days)`, qui compte
des jours **ouvrés** : l'axe des maturités était étiré et la courbe QuantLib ne passait plus
par les taux d'entrée. La comparaison avant/après est regénérée à chaque exécution
(`outputs/reports/curve_alignment_fix_report.md`).

**Calibration** : `a ≈ 9,0·10⁻⁵`, `sigma ≈ 1,06 %`, RMSE de prix 0,0625 (nominal 1).

**Reproduction de la courbe par la simulation (pb)**

| Bucket | RMSE | Erreur max |
|:--|--:|--:|
| 0–5 ans | 1,2 | 1,9 |
| 5–10 ans | 1,6 | 2,8 |
| > 10 ans | 2,5 | 3,2 |
| Global | 2,2 | 3,2 |

![Taux zéro-coupon : marché vs moyenne simulée](docs/images/zero_coupon_rates_market_vs_simulation.png)

![Trajectoires simulées du taux court](docs/images/short_rate_paths.png)

<details>
<summary><code>theta(t)</code> calibré</summary>

![theta(t)](docs/images/theta_t.png)

</details>

### Limites observées

- **Calibration** : la vitesse de retour à la moyenne converge vers `a ≈ 0`, le modèle se
  comporte quasiment comme un Ho-Lee. Avec deux paramètres constants, HW 1F n'ajuste pas
  l'ensemble de la grille : l'erreur de prix relative médiane est d'environ 33 %
  (détail par swaption dans `outputs/tables/calibration_detailed_errors.csv`).
- **Moyenne du taux court** : avec `a` proche de 0, le terme de convexité
  `σ²/(2a²)(1 - e^{-at})² ≈ σ²t²/2` est important. La moyenne simulée de `r_t` suit `alpha(t)`
  (environ 6,8 % à 30 ans) et non le forward `f(0,t)` (environ 1,8 %) ; c'est l'espérance
  des facteurs d'actualisation qui reproduit la courbe.
- **Courbe** : l'interpolation linéaire des zéros donne un forward discontinu aux nœuds,
  d'où l'allure en dents de scie de `theta(t)`.

## Structure

```
├── run_all.py               # Point d'entrée : exécute toute la pipeline
├── config.yaml              # Date d'évaluation, chemins des données, paramètres
├── data/
│   ├── zc_rates.csv         # Courbe zéro-coupon (Maturity, Rate)
│   └── swaption_vols.csv    # Volatilités de swaptions (Expiry, Tenor, Vol)
├── src/
│   ├── curve_builder.py     # Chargement CSV et construction de la courbe QuantLib
│   ├── curve_diagnostics.py # Erreurs aux nœuds, grille dense zéro/forward/discount
│   ├── calibration.py       # Calibration HW sur swaptions (Jamshidian)
│   ├── hw_theta.py          # f(0,t), df/dt, theta(t)
│   ├── simulation.py        # Simulation Monte Carlo r_t = x_t + alpha(t)
│   ├── validation.py        # Courbe simulée vs courbe cible, par bucket
│   ├── hw_model.py          # Construction du modèle et prix zéro-coupon P(t,T)
│   ├── scenario_generator.py# Mise en forme des trajectoires et statistiques
│   ├── plots.py             # Figures
│   ├── reporting.py         # Rapport Markdown final
│   └── utils.py             # Config, logging, grille de temps, buckets
├── tests/                   # Tests pytest
└── docs/                    # Notes de théorie, de méthode et d'interprétation
```

## Installation

Testé avec Python 3.12.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Lancer la pipeline

```bash
python run_all.py
```

Durée : environ 40 secondes. Sorties générées (non versionnées) :

- `outputs/tables/` — paramètres calibrés, erreurs de calibration, diagnostics de courbe,
  `theta(t)`, statistiques de simulation, erreurs de reproduction ;
- `outputs/figures/` — courbes cible vs reproduite, zoom > 10 ans, erreurs, `theta(t)`,
  trajectoires ;
- `outputs/reports/` — `final_report.md` et `curve_alignment_fix_report.md` ;
- `reports/` — exports détaillés de toutes les trajectoires (CSV, environ 40 Mo).

## Tests

```bash
pytest
```

Les tests couvrent : la construction de la courbe (monotonie des discounts, alignement
aux nœuds), la calibration (paramètres positifs), `theta(t)` (valeurs finies, absence de
pics aux nœuds), la simulation (dimensions, `D(0) = 1`, `E[D(T)] ≈ P(0,T)` à l'erreur
Monte Carlo près) et les tables de validation.
