"""Explainable-ML check: do SHAP and permutation importances agree with exact Sobol indices?

Practitioners increasingly explain LCA uncertainty with ML importance scores. Here the exact,
variance-based answer is known (Sobol, results/sobol_*.csv), so the explanations can be graded.

For each target (PV, wind, PV - wind), surrogate (gradient boosting, random forest) and training size
(300, 1000 runs), importance shares per parameter are computed by:
  mean|SHAP|        mean absolute TreeSHAP value (the usual global SHAP summary)
  SHAP variance     Var(SHAP_i) / sum_j Var(SHAP_j)  (variance-based, closest to Sobol S1)
  permutation       drop in R2 on a held-out set when the parameter is shuffled
and compared with the exact total-order Sobol indices (normalised to sum to 1) by:
  Spearman rank correlation, top-3 agreement, max absolute share error, and the rank given to the
  shared steel factor (which matters for each system but cancels in the PV - wind comparison).

Run:  .\\env\\Scripts\\python.exe src\\xai.py
Writes results/xai_shares.csv and results/xai_summary.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis  # noqa: E402
import params  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
TARGETS = ("pv", "wind", "pv_minus_wind")
N_TRAIN = (300, 1000)
N_TEST = 2000
MODELS = {
    "gradient boosting": lambda: GradientBoostingRegressor(n_estimators=500, learning_rate=0.05, max_depth=3,
                                                           subsample=0.8, random_state=0),
    "random forest": lambda: RandomForestRegressor(n_estimators=300, min_samples_leaf=2, n_jobs=-1, random_state=0),
}


def shares(v: np.ndarray) -> np.ndarray:
    v = np.clip(np.asarray(v, dtype=float), 0, None)
    return v / v.sum() if v.sum() > 0 else v


def main() -> None:
    rows, summ = [], []
    for t in TARGETS:
        target = analysis.TARGETS[t]
        names = analysis.influential(target, params.uncertain_names())
        exact = pd.read_csv(RESULTS / f"sobol_{t}.csv").set_index("parameter").ST.reindex(names).fillna(0).to_numpy()
        exact_sh = shares(exact)
        f = lambda u: analysis.evaluate(target, u, names) * 1000  # noqa: E731
        rng = np.random.default_rng(3)
        u_te = rng.random((N_TEST, len(names)))
        y_te = f(u_te)
        for n in N_TRAIN:
            u_tr = np.random.default_rng(100 + n).random((n, len(names)))
            y_tr = f(u_tr)
            for mname, make in MODELS.items():
                m = make().fit(u_tr, y_tr)
                r2 = m.score(u_te, y_te)
                sv = shap.TreeExplainer(m).shap_values(u_te)
                perm = permutation_importance(m, u_te, y_te, n_repeats=5, random_state=0, scoring="r2").importances_mean
                methods = {"mean|SHAP|": np.mean(np.abs(sv), axis=0),
                           "SHAP variance": np.var(sv, axis=0),
                           "permutation": perm}
                for meth, imp in methods.items():
                    sh = shares(imp)
                    for i, p in enumerate(names):
                        rows.append({"target": t, "model": mname, "n_train": n, "method": meth,
                                     "parameter": p, "share": sh[i], "exact_ST_share": exact_sh[i]})
                    rank = lambda a, p="ef_steel": int(np.argsort(-a).tolist().index(names.index(p)) + 1) if p in names else None  # noqa: E731
                    summ.append({"target": t, "model": mname, "n_train": n, "method": meth, "surrogate_R2": r2,
                                 "spearman": float(spearmanr(sh, exact_sh).statistic),
                                 "top3_match": len(set(np.argsort(-sh)[:3]) & set(np.argsort(-exact_sh)[:3])) / 3,
                                 "max_abs_share_error": float(np.max(np.abs(sh - exact_sh))),
                                 "steel_rank_method": rank(sh), "steel_rank_exact": rank(exact_sh),
                                 "steel_share_method": float(sh[names.index("ef_steel")]) if "ef_steel" in names else None,
                                 "steel_share_exact": float(exact_sh[names.index("ef_steel")]) if "ef_steel" in names else None})
                    s = summ[-1]
                    print(f"{t:14s} {mname:17s} n={n:4d} {meth:13s} R2={r2:.3f} rho={s['spearman']:.2f} "
                          f"top3={s['top3_match']:.2f} maxerr={s['max_abs_share_error']:.3f} "
                          f"steel rank {s['steel_rank_method']} vs exact {s['steel_rank_exact']}")
    pd.DataFrame(rows).to_csv(RESULTS / "xai_shares.csv", index=False, float_format="%.5f")
    pd.DataFrame(summ).to_csv(RESULTS / "xai_summary.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
