"""Dependent inputs: Gaussian copula, exact conditional sampling and exact Shapley effects.

Inputs keep their marginal distributions (params.from_unit maps quantiles to parameter values) and are made
dependent through a Gaussian copula: z ~ N(0, C), u = Phi(z). For this structure the conditional distribution of
the remaining inputs given a subset is Gaussian in z-space, so  v(S) = Var(E[Y | X_S]) / Var(Y)  can be estimated
by nested Monte Carlo with exact conditional draws (bias-corrected for the inner noise).

Shapley effects (Owen 2014; Song et al. 2016) allocate the output variance to inputs with the Shapley value of the
game v(S). They are defined for dependent inputs, are non-negative and sum to 1:
    Sh_i = sum_{S not containing i} |S|! (d-|S|-1)! / d!  [ v(S u {i}) - v(S) ]

Validation: for a linear model of Gaussian inputs v(S) is analytic, and the nested-MC estimator reproduces it
(see validate()).  For independent inputs Sh_i must lie between the first-order and total-order Sobol indices.
"""
import math
from itertools import combinations

import numpy as np
from scipy import stats

import model
import params


def make_corr(names, rho, pairs):
    """Correlation matrix: identity except for the listed pairs (name_a, name_b, sign), set to sign * rho."""
    idx = {n: i for i, n in enumerate(names)}
    c = np.eye(len(names))
    for a, b, sgn in pairs:
        c[idx[a], idx[b]] = c[idx[b], idx[a]] = sgn * rho
    np.linalg.cholesky(c)  # raises if not positive definite
    return c


def sample_u(c, n, rng):
    z = rng.standard_normal((n, c.shape[0])) @ np.linalg.cholesky(c).T
    return stats.norm.cdf(z)


def make_f(names, target="pv_minus_wind"):
    """Model output (g CO2e/kWh) as a function of the quantiles u of `names`; all other parameters at central values."""
    central = params.central()

    def f(u):
        vals = params.from_unit(u, names)
        p = dict(central)
        p.update({k: vals[k] for k in names})
        t = model.totals(p)
        if target == "pv_minus_wind":
            return (np.asarray(t["pv"]) - np.asarray(t["wind"])) * 1000
        return np.asarray(t[target]) * 1000

    return f


def v_subset(f, c, subset, n_outer, n_inner, rng):
    """Var(E[Y | X_S]) by nested Monte Carlo with exact Gaussian conditional draws (bias-corrected)."""
    d = c.shape[0]
    s = list(subset)
    t = [i for i in range(d) if i not in s]
    zs = rng.standard_normal((n_outer, len(s))) @ np.linalg.cholesky(c[np.ix_(s, s)]).T
    k = c[np.ix_(t, s)] @ np.linalg.inv(c[np.ix_(s, s)])
    cov = c[np.ix_(t, t)] - k @ c[np.ix_(s, t)]
    lc = np.linalg.cholesky(cov + 1e-12 * np.eye(len(t)))
    zt = (zs @ k.T)[:, None, :] + rng.standard_normal((n_outer, n_inner, len(t))) @ lc.T
    z = np.empty((n_outer, n_inner, d))
    z[:, :, s] = zs[:, None, :]
    z[:, :, t] = zt
    y = f(stats.norm.cdf(z.reshape(-1, d))).reshape(n_outer, n_inner)
    return float(y.mean(1).var(ddof=1) - y.var(1, ddof=1).mean() / n_inner)


def game_values(f, c, n_outer=2000, n_inner=200, n_total=200_000, seed=0):
    """v(S) for every subset S (dict keyed by sorted tuples), plus the total variance."""
    rng = np.random.default_rng(seed)
    d = c.shape[0]
    big_v = float(f(sample_u(c, n_total, rng)).var(ddof=1))
    v = {(): 0.0, tuple(range(d)): big_v}
    for r in range(1, d):
        for s in combinations(range(d), r):
            v[s] = v_subset(f, c, s, n_outer, n_inner, rng)
    return v, big_v


def shapley_from_game(v, d, big_v):
    sh = np.zeros(d)
    for i in range(d):
        others = [j for j in range(d) if j != i]
        for r in range(d):
            w = math.factorial(r) * math.factorial(d - r - 1) / math.factorial(d)
            for s in combinations(others, r):
                sh[i] += w * (v[tuple(sorted(s + (i,)))] - v[tuple(sorted(s))])
    return sh / big_v


def indices_from_game(v, d, big_v):
    """First-order (closed) and total Sobol-type indices from the same game, for the independent-input check."""
    first = np.array([v[(i,)] / big_v for i in range(d)])
    total = np.array([1 - v[tuple(j for j in range(d) if j != i)] / big_v for i in range(d)])
    return first, total


def linear_gaussian_game(beta, c):
    """Analytic v(S)/Var(Y) for Y = beta' z, z ~ N(0, C)."""
    d = len(beta)
    big_v = beta @ c @ beta
    v = {(): 0.0, tuple(range(d)): 1.0}
    for r in range(1, d):
        for s in combinations(range(d), r):
            sl = list(s)
            col = c[:, sl]
            v[s] = float(beta @ col @ np.linalg.inv(c[np.ix_(sl, sl)]) @ col.T @ beta / big_v)
    return v, big_v


def validate(seed=0):
    """Nested-MC Shapley effects vs the analytic answer for a linear-Gaussian model with dependent inputs."""
    rng = np.random.default_rng(seed)
    d = 5
    beta = np.array([1.0, -0.7, 0.5, 0.3, 0.9])
    c = np.eye(d)
    c[0, 1] = c[1, 0] = 0.8
    c[2, 3] = c[3, 2] = -0.6
    c[0, 4] = c[4, 0] = 0.4
    np.linalg.cholesky(c)
    f = lambda u: stats.norm.ppf(np.clip(u, 1e-12, 1 - 1e-12)) @ beta  # noqa: E731
    v_exact, bv = linear_gaussian_game(beta, c)
    sh_exact = shapley_from_game({k: x * bv for k, x in v_exact.items()}, d, bv)
    v_mc, bv_mc = game_values(f, c, n_outer=3000, n_inner=300, seed=seed)
    sh_mc = shapley_from_game(v_mc, d, bv_mc)
    err = float(np.max(np.abs(sh_exact - sh_mc)))
    print(f"validation (linear-Gaussian, d=5, dependent): analytic {np.round(sh_exact, 3)} | nested MC {np.round(sh_mc, 3)} | max abs error {err:.3f}")
    return err


if __name__ == "__main__":
    import sys
    sys.exit(0 if validate() < 0.02 else 1)
