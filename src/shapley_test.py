"""Explanations under correlated inputs, graded against exact Shapley effects.

Target: PV - wind (g CO2e/kWh), reduced to the 8 most influential parameters (others at central values) so that
exact Shapley effects can be computed. The 8 inputs keep their marginals and are made dependent through a Gaussian
copula with three pairs (assumed, not estimated from data; they are scenarios):
    ef_steel ~ ef_aluminium            +rho  (both follow the energy mix of materials production)
    irradiation ~ performance_ratio    -rho  (hot, sunny sites derate)
    lifetime_pv ~ lifetime_wind        +rho  (common durability assumptions across technologies)
rho in {0, 0.3, 0.6, 0.9}.

For each rho:
  exact        Shapley effects by nested Monte Carlo with exact conditional draws (src/dependence.py)
  linear rule  analytic Shapley effects of the model linearised at the central point in z-space
  ML           gradient boosting trained on 3,000 correlated draws (3 repetitions), explained by
               - TreeSHAP interventional (background data) and path-dependent (the default of shap.TreeExplainer)
                 summarised as mean|phi| shares and as covariance shares Cov(phi_i, f) / Var(f)
               - permutation importance (drop in R2, shares)
               - baseline: Sobol total-order indices that ignore the dependence (normalised)
  Grades: Spearman rank correlation, total-variation distance 0.5 * sum|share - exact|, max abs share error, top-3 match.

Run:  .\\env\\Scripts\\python.exe src\\shapley_test.py      (about 15 minutes)
Writes results/shapley_exact.csv, shapley_ml.csv, shapley_summary.csv, shapley_validation.csv, shapley_variance.csv
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from scipy import stats
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import permutation_importance

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dependence as dep  # noqa: E402
import sobol  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
NAMES = ["steel_mount", "irradiation", "lifetime_wind", "lifetime_pv", "performance_ratio", "cf_wind", "ef_steel",
         "ef_aluminium"]
PAIRS = [("ef_steel", "ef_aluminium", 1), ("irradiation", "performance_ratio", -1), ("lifetime_pv", "lifetime_wind", 1)]
RHOS = [0.0, 0.3, 0.6, 0.9]
N_TRAIN, N_TEST, N_BG, REPS = 3000, 1500, 200, 3
METHODS = ["SHAP mean|phi| (interventional)", "SHAP mean|phi| (path-dependent)", "SHAP covariance (interventional)",
           "SHAP covariance (path-dependent)", "permutation importance", "Sobol ignoring dependence"]


def shares(x):
    x = np.clip(np.asarray(x, dtype=float), 0, None)
    return x / x.sum()


def grade(est, exact):
    return {"spearman": float(stats.spearmanr(est, exact).statistic),
            "tv_distance": float(0.5 * np.abs(est - exact).sum()),
            "max_abs_error": float(np.abs(est - exact).max()),
            "top3_match": len(set(np.argsort(-est)[:3]) & set(np.argsort(-exact)[:3])) / 3}


def linear_rule(f, c, h=0.3):
    """Analytic Shapley effects of the model linearised in z-space at the centre."""
    d = c.shape[0]
    g = np.zeros(d)
    for i in range(d):
        zp, zm = np.zeros((1, d)), np.zeros((1, d))
        zp[0, i], zm[0, i] = h, -h
        g[i] = (f(stats.norm.cdf(zp))[0] - f(stats.norm.cdf(zm))[0]) / (2 * h)
    v, bv = dep.linear_gaussian_game(g, c)
    return dep.shapley_from_game({k: x * bv for k, x in v.items()}, d, bv), float(bv)


def explain(f, c, rho, rep, base_st):
    rng = np.random.default_rng(1000 * rep + int(rho * 100))
    u_tr, u_te = dep.sample_u(c, N_TRAIN, rng), dep.sample_u(c, N_TEST, rng)
    y_tr, y_te = f(u_tr), f(u_te)
    m = GradientBoostingRegressor(n_estimators=500, learning_rate=0.05, max_depth=3, subsample=0.8, random_state=rep)
    m.fit(u_tr, y_tr)
    r2 = float(m.score(u_te, y_te))
    out = {}
    for mode, expl in (("interventional", shap.TreeExplainer(m, data=u_tr[:N_BG], feature_perturbation="interventional")),
                       ("path-dependent", shap.TreeExplainer(m))):
        phi = np.asarray(expl.shap_values(u_te, check_additivity=False))
        tot = phi.sum(axis=1)
        out[f"SHAP mean|phi| ({mode})"] = np.abs(phi).mean(axis=0)
        out[f"SHAP covariance ({mode})"] = np.array([np.cov(phi[:, i], tot)[0, 1] for i in range(phi.shape[1])]) / tot.var(ddof=1)
    out["permutation importance"] = permutation_importance(m, u_te, y_te, n_repeats=5, random_state=rep, scoring="r2").importances_mean
    out["Sobol ignoring dependence"] = base_st
    return {k: shares(v) for k, v in out.items()}, r2


def main() -> None:
    f = dep.make_f(NAMES)
    d = len(NAMES)
    # baseline: Sobol total-order indices of the independent model
    a, b, ab = sobol.saltelli_matrices(2 ** 13, d, np.random.default_rng(5))
    base = sobol.indices(f(a), f(b), np.array([f(ab[i]) for i in range(d)]), n_boot=1)
    base_st = shares(base["ST"])
    exact_rows, ml_rows, var_rows = [], [], []
    check = {}
    for rho in RHOS:
        t0 = time.time()
        c = dep.make_corr(NAMES, rho, PAIRS)
        v, bv = dep.game_values(f, c, seed=11)
        sh = dep.shapley_from_game(v, d, bv)
        lin, bv_lin = linear_rule(f, c)
        first, total = dep.indices_from_game(v, d, bv)
        if rho == 0:
            check["rho0_bracket_violation"] = float(max(np.max(first - sh), np.max(sh - total), 0))
        if rho == 0.9:
            v2, bv2 = dep.game_values(f, c, seed=23)
            check["rho09_seed_noise_max_abs"] = float(np.max(np.abs(dep.shapley_from_game(v2, d, bv2) - sh)))
        var_rows.append({"rho": rho, "sd_diff_mc": bv ** 0.5, "sd_diff_linear_rule": bv_lin ** 0.5})
        for i, nm in enumerate(NAMES):
            exact_rows.append({"rho": rho, "parameter": nm, "shapley_exact": sh[i], "linear_rule": lin[i],
                               "first_order_closed": first[i], "total_order": total[i]})
        for rep in range(REPS):
            est, r2 = explain(f, c, rho, rep, base_st)
            for meth, s in est.items():
                for i, nm in enumerate(NAMES):
                    ml_rows.append({"rho": rho, "rep": rep, "method": meth, "parameter": nm, "share": s[i],
                                    "surrogate_R2": r2})
        print(f"rho={rho}: exact Shapley {np.round(sh, 3)}  ({time.time() - t0:.0f}s)", flush=True)
    ex, ml = pd.DataFrame(exact_rows), pd.DataFrame(ml_rows)
    ex.to_csv(RESULTS / "shapley_exact.csv", index=False, float_format="%.5f")
    ml.to_csv(RESULTS / "shapley_ml.csv", index=False, float_format="%.5f")
    pd.DataFrame(var_rows).to_csv(RESULTS / "shapley_variance.csv", index=False, float_format="%.4f")
    # grades
    rows = []
    for (rho, rep, meth), g in ml.groupby(["rho", "rep", "method"]):
        exact = ex[ex.rho == rho].set_index("parameter").shapley_exact.reindex(NAMES).to_numpy()
        est = g.set_index("parameter").share.reindex(NAMES).to_numpy()
        rows.append({"rho": rho, "rep": rep, "method": meth, "surrogate_R2": g.surrogate_R2.iloc[0], **grade(est, exact)})
    lin_rows = []
    for rho, g in ex.groupby("rho"):
        lin_rows.append({"rho": rho, "rep": 0, "method": "linear rule (analytic)", "surrogate_R2": np.nan,
                         **grade(g.set_index("parameter").linear_rule.reindex(NAMES).to_numpy(),
                                 g.set_index("parameter").shapley_exact.reindex(NAMES).to_numpy())})
    gr = pd.concat([pd.DataFrame(rows), pd.DataFrame(lin_rows)])
    summ = gr.groupby(["rho", "method"], as_index=False).mean(numeric_only=True).drop(columns="rep")
    summ.to_csv(RESULTS / "shapley_summary.csv", index=False, float_format="%.4f")
    val = {"toy_linear_gaussian_max_abs_error": dep.validate(), **check}
    pd.DataFrame([val]).to_csv(RESULTS / "shapley_validation.csv", index=False, float_format="%.4f")
    print("\nvalidation:", val)
    piv = summ.pivot(index="method", columns="rho", values="max_abs_error")
    print("\nmax abs share error vs exact Shapley effects:\n" + piv.round(3).to_string())
    piv = summ.pivot(index="method", columns="rho", values="spearman")
    print("\nSpearman vs exact:\n" + piv.round(2).to_string())


if __name__ == "__main__":
    main()
