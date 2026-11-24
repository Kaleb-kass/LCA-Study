"""Surrogate stress-test: can ML surrogates replace the LCA model for uncertainty and sensitivity?

The parametric model is cheap, so the exact answer is always available. For each target (PV, wind,
PV - wind) and each surrogate (linear regression, random forest, gradient boosting, Gaussian
process), trained on n runs (n = 100, 300, 1000; 3 repetitions):
  (a) interpolation   train and test on the full parameter space
  (b) extrapolation   train inside the central box u in [0.1, 0.9]^d (u = parameter quantiles),
                      test on points with at least one parameter outside that box
  (c) sensitivity     Sobol total-order indices computed on the surrogate vs on the exact model
Features are the parameter quantiles u (all on [0, 1]); outputs in g CO2e/kWh.

Run:  .\\env\\Scripts\\python.exe src\\surrogates.py      (several minutes)
Writes results/surrogate_performance.csv and results/surrogate_sobol.csv
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
from sklearn.linear_model import LinearRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis  # noqa: E402
import params  # noqa: E402
import sobol  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
TARGETS = {k: analysis.TARGETS[k] for k in ("pv", "wind", "pv_minus_wind")}
N_TRAIN = (100, 300, 1000)
REPS = 3
N_TEST = 5000
N_SOBOL = 2 ** 11
BOX = (0.1, 0.9)


def surrogates(d: int) -> dict:
    return {
        "linear": lambda: LinearRegression(),
        "random forest": lambda: RandomForestRegressor(n_estimators=300, min_samples_leaf=2, n_jobs=-1, random_state=0),
        "gradient boosting": lambda: GradientBoostingRegressor(n_estimators=500, learning_rate=0.05, max_depth=3,
                                                               subsample=0.8, random_state=0),
        "gaussian process": lambda: GaussianProcessRegressor(
            ConstantKernel() * RBF(length_scale=np.ones(d), length_scale_bounds=(1e-2, 1e3)) + WhiteKernel(1e-3),
            normalize_y=True, n_restarts_optimizer=1, random_state=0),
    }


def metrics(y, yhat) -> dict:
    err = yhat - y
    return {"R2": 1 - np.sum(err ** 2) / np.sum((y - y.mean()) ** 2),
            "rel_RMSE": np.sqrt(np.mean(err ** 2)) / np.mean(np.abs(y)),
            "max_rel_err": np.max(np.abs(err) / np.abs(y).clip(min=1e-9))}


def main() -> None:
    perf, sens = [], []
    for tname, target in TARGETS.items():
        names = analysis.influential(target, params.uncertain_names())
        d = len(names)
        f = lambda u: analysis.evaluate(target, u, names) * 1000  # noqa: E731  g CO2e/kWh
        rng = np.random.default_rng(7)
        u_in = rng.random((N_TEST, d))
        y_in = f(u_in)
        u_out = rng.random((N_TEST * 4, d))
        u_out = u_out[np.any((u_out < BOX[0]) | (u_out > BOX[1]), axis=1)][:N_TEST]
        y_out = f(u_out)
        a, b, ab = sobol.saltelli_matrices(N_SOBOL, d, np.random.default_rng(11))
        exact = sobol.indices(f(a), f(b), np.array([f(ab[i]) for i in range(d)]), n_boot=1)["ST"]
        for n in N_TRAIN:
            for rep in range(REPS):
                r = np.random.default_rng(1000 * n + rep)
                u_tr = r.random((n, d))
                u_box = BOX[0] + (BOX[1] - BOX[0]) * r.random((n, d))
                for mname, make in surrogates(d).items():
                    t0 = time.time()
                    m_full = make().fit(u_tr, f(u_tr))
                    m_box = make().fit(u_box, f(u_box))
                    perf.append({"target": tname, "model": mname, "n_train": n, "rep": rep, "setting": "interpolation",
                                 **metrics(y_in, m_full.predict(u_in))})
                    perf.append({"target": tname, "model": mname, "n_train": n, "rep": rep, "setting": "extrapolation",
                                 **metrics(y_out, m_box.predict(u_out))})
                    g = m_full.predict
                    st = sobol.indices(g(a), g(b), np.array([g(ab[i]) for i in range(d)]), n_boot=1)["ST"]
                    top_exact, top_sur = set(np.argsort(-exact)[:3]), set(np.argsort(-st)[:3])
                    sens.append({"target": tname, "model": mname, "n_train": n, "rep": rep,
                                 "max_abs_ST_error": float(np.max(np.abs(st - exact))),
                                 "spearman_ST": float(spearmanr(st, exact).statistic),
                                 "top3_match": len(top_exact & top_sur) / 3})
                    print(f"{tname:14s} {mname:17s} n={n:5d} rep={rep}  R2_in={perf[-2]['R2']:.3f} "
                          f"R2_out={perf[-1]['R2']:.3f}  ST_err={sens[-1]['max_abs_ST_error']:.3f}  ({time.time()-t0:.1f}s)")
    pd.DataFrame(perf).to_csv(RESULTS / "surrogate_performance.csv", index=False, float_format="%.4f")
    pd.DataFrame(sens).to_csv(RESULTS / "surrogate_sobol.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
