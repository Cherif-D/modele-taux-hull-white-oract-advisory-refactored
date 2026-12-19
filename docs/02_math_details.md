# 02 - Math Details

## Notations
- `P(0,T)`: prix zéro-coupon initial.
- `R(0,T)`: taux zéro-coupon continu, `P(0,T)=exp(-R(0,T)T)`.
- `f(0,t)`: forward instantané.

## Hull-White 1F
`dr_t = (theta(t)-a r_t)dt + sigma dW_t`.

## Formule de theta
`theta(t) = d/dt f(0,t) + a f(0,t) + (sigma^2/(2a))(1-exp(-2at))`.

## Prix obligataire
`P(t,T)=A(t,T)exp(-B(t,T)r_t)` avec
- `B(t,T)=(1-exp(-a(T-t)))/a`
- `A(t,T)` dépend de la courbe initiale et de `(a,sigma)`.

## Discrétisation utilisée
On simule exactement la composante OU:
`x_{t+dt}=x_t exp(-a dt)+sigma sqrt((1-exp(-2a dt))/(2a)) Z`
et `r_t=x_t+alpha(t)` avec `alpha(t)` construit depuis `f(0,t)`.

## Point critique long terme
Les erreurs de dérivée numérique de `f(0,t)` et les pas de simulation trop grands créent des biais cumulés sur les maturités longues.
