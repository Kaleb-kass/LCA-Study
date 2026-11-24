"""Variance-based global sensitivity analysis (Sobol indices) in NumPy.

Sampling: Saltelli (2010) scheme with matrices A, B and A_B^(i) (column i of A replaced by B).
Estimators: first order S_i  = mean(f_B * (f_AB_i - f_A)) / V        (Saltelli et al. 2010)
            total     ST_i = mean((f_A - f_AB_i)^2) / (2 V)           (Jansen 1999)
Confidence intervals by bootstrap over the N base rows.
Validated on the Ishigami function, whose indices are known analytically (run this file).
"""
import numpy as np


def saltelli_matrices(n: int, d: int, rng: np.random.Generator):
    a = rng.random((n, d))
    b = rng.random((n, d))
    ab = np.repeat(a[None, :, :], d, axis=0)
    for i in range(d):
        ab[i, :, i] = b[:, i]
    return a, b, ab


def indices(f_a, f_b, f_ab, n_boot: int = 500, rng=None):
    """f_a, f_b: (n,), f_ab: (d, n). Returns dict with S1, ST and 95% bootstrap CIs."""
    rng = rng or np.random.default_rng(0)
    n, d = len(f_a), f_ab.shape[0]
    # Centre the outputs: the indices are unchanged in theory, but the S1 estimator's sampling error
    # grows with mean/sd, which matters for outputs like gas (mean >> sd).
    m = np.mean(np.concatenate([f_a, f_b]))
    f_a, f_b, f_ab = f_a - m, f_b - m, f_ab - m

    def est(idx):
        fa, fb, fab = f_a[idx], f_b[idx], f_ab[:, idx]
        v = np.var(np.concatenate([fa, fb]), ddof=1)
        s1 = np.mean(fb * (fab - fa), axis=1) / v
        st = 0.5 * np.mean((fa - fab) ** 2, axis=1) / v
        return s1, st

    s1, st = est(np.arange(n))
    boot = [est(rng.integers(0, n, n)) for _ in range(n_boot)]
    b1 = np.array([b[0] for b in boot])
    bt = np.array([b[1] for b in boot])
    return {"S1": s1, "ST": st,
            "S1_lo": np.percentile(b1, 2.5, axis=0), "S1_hi": np.percentile(b1, 97.5, axis=0),
            "ST_lo": np.percentile(bt, 2.5, axis=0), "ST_hi": np.percentile(bt, 97.5, axis=0)}


def ishigami(x, a=7.0, b=0.1):
    x = -np.pi + 2 * np.pi * x  # unit cube -> [-pi, pi]
    return np.sin(x[..., 0]) + a * np.sin(x[..., 1]) ** 2 + b * x[..., 2] ** 4 * np.sin(x[..., 0])


def ishigami_exact(a=7.0, b=0.1):
    v1 = 0.5 * (1 + b * np.pi ** 4 / 5) ** 2
    v2 = a ** 2 / 8
    v13 = b ** 2 * np.pi ** 8 * (1 / 18 - 1 / 50)
    v = v1 + v2 + v13
    return np.array([v1, v2, 0]) / v, np.array([v1 + v13, v2, v13]) / v


def validate(n: int = 2 ** 14, tol: float = 0.02) -> None:
    rng = np.random.default_rng(42)
    a, b, ab = saltelli_matrices(n, 3, rng)
    r = indices(ishigami(a), ishigami(b), ishigami(ab), n_boot=200)
    s1x, stx = ishigami_exact()
    print("Ishigami  S1 est", np.round(r["S1"], 3), "exact", np.round(s1x, 3))
    print("          ST est", np.round(r["ST"], 3), "exact", np.round(stx, 3))
    assert np.all(np.abs(r["S1"] - s1x) < tol) and np.all(np.abs(r["ST"] - stx) < tol)
    print(f"Sobol estimator validated (|error| < {tol})")


if __name__ == "__main__":
    validate()
