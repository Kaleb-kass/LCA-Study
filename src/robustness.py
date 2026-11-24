"""Robustness of the conclusions to our own distributional assumptions.

The spreads of single-source background factors (assumption A1: triangular +/-20 %) and, more generally, all
parametric spreads are assumptions. Here they are changed and the main conclusions re-computed:
  baseline                     as in the paper
  A1 spread +/-10 %            narrower
  A1 spread +/-40 %            wider
  A1 uniform +/-20 %           same bounds, uniform instead of triangular
  all spreads x0.5             every uniform/triangular half-width and lognormal log-SD halved
  all spreads x2               ... doubled
For each: medians and 95 % intervals, P(wind < PV), and the Sobol total-order index of the steel factor for wind,
PV and PV - wind (N = 4,096 base samples).

Run:  .\\env\\Scripts\\python.exe src\\robustness.py      Writes results/robustness.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis  # noqa: E402
import model  # noqa: E402
import params  # noqa: E402
import sobol  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
N_BASE = 2 ** 12


def modified_table(base: pd.DataFrame, a1=1.0, scale=1.0, a1_uniform=False) -> pd.DataFrame:
    t = base.copy()
    for i, r in t.iterrows():
        d = r.distribution
        if "A1" in str(r.processing_note) and d == "triangular":
            mode, half = r.p2, 0.2 * r.p2 * a1
            if a1_uniform:
                t.loc[i, ["distribution", "p1", "p2", "p3"]] = ["uniform", mode - half, mode + half, np.nan]
            else:
                t.loc[i, ["p1", "p3"]] = [mode - half, mode + half]
            r = t.loc[i]
            d = r.distribution
        if scale != 1.0:
            # physical floor: a scaled lower bound never goes below 10 % of the central value (no negative factors)
            if d == "uniform":
                mid, hw = (r.p1 + r.p2) / 2, (r.p2 - r.p1) / 2
                t.loc[i, ["p1", "p2"]] = [max(mid - scale * hw, 0.1 * mid), mid + scale * hw]
            elif d == "triangular":
                t.loc[i, ["p1", "p3"]] = [max(r.p2 - scale * (r.p2 - r.p1), 0.1 * r.p2), r.p2 + scale * (r.p3 - r.p2)]
            elif d == "lognormal":
                t.loc[i, "p2"] = r.p2 ** scale
    return t


def st_of(target_name: str, names: list[str], rng) -> pd.Series:
    target = analysis.TARGETS[target_name]
    a, b, ab = sobol.saltelli_matrices(N_BASE, len(names), rng)
    f = lambda u: analysis.evaluate(target, u, names)  # noqa: E731
    r = sobol.indices(f(a), f(b), np.array([f(ab[i]) for i in range(len(names))]), n_boot=1)
    return pd.Series(r["ST"], index=names)


def main() -> None:
    base = params.load_table()
    names = {t: pd.read_csv(RESULTS / f"sobol_{t}.csv").parameter.tolist() for t in ("wind", "pv", "pv_minus_wind")}
    scenarios = {
        "baseline": {}, "A1 spread +/-10%": {"a1": 0.5}, "A1 spread +/-40%": {"a1": 2.0},
        "A1 uniform +/-20%": {"a1_uniform": True}, "all spreads x0.5": {"scale": 0.5}, "all spreads x2": {"scale": 2.0},
    }
    rows = []
    for label, kw in scenarios.items():
        params.use_table(modified_table(base, **kw))
        try:
            s = params.sample(analysis.N_MC, np.random.default_rng(analysis.SEED))
            t = {k: np.asarray(v) * 1000 for k, v in model.totals(s).items()}
            row = {"scenario": label}
            for k in ("gas", "pv", "wind"):
                row[f"{k}_median"] = np.median(t[k])
                row[f"{k}_p2.5"], row[f"{k}_p97.5"] = np.percentile(t[k], [2.5, 97.5])
            row["P(wind<PV)"] = float(np.mean(t["wind"] < t["pv"]))
            rng = np.random.default_rng(analysis.SEED + 3)
            st = {k: st_of(k, names[k], rng) for k in ("wind", "pv", "pv_minus_wind")}
            row["ST_steel_wind"], row["ST_steel_pv"], row["ST_steel_diff"] = (st[k]["ef_steel"] for k in ("wind", "pv", "pv_minus_wind"))
            row["top3_diff"] = ", ".join(st["pv_minus_wind"].sort_values(ascending=False).index[:3])
            rows.append(row)
            print(f"{label:20s} P(wind<PV)={row['P(wind<PV)']:.3f}  PV {row['pv_median']:.1f} [{row['pv_p2.5']:.1f}-{row['pv_p97.5']:.1f}]  "
                  f"steel ST wind/PV/diff = {row['ST_steel_wind']:.2f}/{row['ST_steel_pv']:.2f}/{row['ST_steel_diff']:.2f}  top3: {row['top3_diff']}")
        finally:
            params.use_table(None)
    pd.DataFrame(rows).to_csv(RESULTS / "robustness.csv", index=False, float_format="%.4g")


if __name__ == "__main__":
    main()
