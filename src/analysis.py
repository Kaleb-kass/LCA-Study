"""Monte Carlo (joint, correlated), wind validation, and Sobol indices.

Run:  .\\env\\Scripts\\python.exe src\\analysis.py
Outputs (results/):
  mc_totals.csv          one row per run: g CO2e/kWh for gas, wind, pv (shared parameter draws)
  mc_summary.csv         mean, median, 2.5/97.5 percentiles per system
  mc_comparison.csv      probabilities of each ranking between systems
  sobol_<target>.csv     first/total-order indices with bootstrap 95% CIs
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402
import params  # noqa: E402
import sobol  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
SEED = 20261124
N_MC = 10_000
N_SOBOL = 2 ** 13

TARGETS = {
    "gas": lambda p: model.totals(p)["gas"],
    "wind": lambda p: model.totals(p)["wind"],
    "pv": lambda p: model.totals(p)["pv"],
    "pv_minus_wind": lambda p: model.totals(p)["pv"] - model.totals(p)["wind"],
}


def monte_carlo() -> pd.DataFrame:
    s = params.sample(N_MC, np.random.default_rng(SEED))
    t = model.totals(s)
    df = pd.DataFrame({k: np.asarray(v) * 1000 for k, v in t.items()})  # g CO2e/kWh
    df.to_csv(RESULTS / "mc_totals.csv", index=False, float_format="%.5g")
    summ = df.describe(percentiles=[0.025, 0.5, 0.975]).T[["mean", "2.5%", "50%", "97.5%", "std"]]
    summ.index.name = "system"
    summ.to_csv(RESULTS / "mc_summary.csv", float_format="%.4g")
    comp = pd.DataFrame([
        {"comparison": "P(wind < pv)", "probability": float(np.mean(df.wind < df.pv))},
        {"comparison": "P(pv < wind)", "probability": float(np.mean(df.pv < df.wind))},
        {"comparison": "P(pv < gas)", "probability": float(np.mean(df.pv < df.gas))},
        {"comparison": "P(wind < gas)", "probability": float(np.mean(df.wind < df.gas))},
        {"comparison": "median pv / wind ratio", "probability": float(np.median(df.pv / df.wind))},
        {"comparison": "corr(pv, wind) from shared factors", "probability": float(np.corrcoef(df.pv, df.wind)[0, 1])},
    ])
    comp.to_csv(RESULTS / "mc_comparison.csv", index=False, float_format="%.4g")
    print(summ.round(1).to_string())
    print(comp.round(3).to_string(index=False))
    return df


def sensitivity_mounting(scales=(0.25, 0.5, 0.75, 1.0)) -> pd.DataFrame:
    """What-if: the only open ground-mount inventory (IEA PVPS 2020, Table 36, Mont Soleil) is a heavy,
    dated structure. Scale its steel and concrete per m2 and re-run the joint Monte Carlo (same draws)."""
    s = params.sample(N_MC, np.random.default_rng(SEED))
    rows = []
    for k in scales:
        p = dict(s, steel_mount=s["steel_mount"] * k, concrete_mount=s["concrete_mount"] * k)
        t = model.totals(p)
        pv, wind = np.asarray(t["pv"]) * 1000, np.asarray(t["wind"]) * 1000
        rows.append({"mounting_scale": k, "pv_median": np.median(pv), "pv_p2.5": np.percentile(pv, 2.5),
                     "pv_p97.5": np.percentile(pv, 97.5), "P(wind < pv)": float(np.mean(wind < pv))})
    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "sensitivity_mounting.csv", index=False, float_format="%.4g")
    print(df.round(3).to_string(index=False))
    return df


def _base(n: int) -> dict:
    """Central values broadcast to n runs (wind plant: index 0, overwritten when wind_model varies)."""
    c = params.central()
    return {k: (np.zeros(n, dtype=int) if v is None else np.full(n, v)) for k, v in c.items()}


def influential(target, names, n=400, rng=None) -> list[str]:
    """Parameters that change the target when varied alone (others at central values)."""
    s = params.sample(n, rng or np.random.default_rng(1))
    keep = []
    for nm in names:
        p = _base(n)
        p[nm] = s[nm]
        if np.ptp(np.asarray(target(p))) > 0:
            keep.append(nm)
    return keep


def evaluate(target, u: np.ndarray, names: list[str]) -> np.ndarray:
    """Target evaluated at unit-cube points u (columns = names); other parameters at central values."""
    p = _base(len(u))
    p.update({k: v for k, v in params.from_unit(u, names).items() if k in names})
    return np.asarray(target(p))


def run_sobol(name, target, names=None) -> pd.DataFrame:
    """Sobol indices of `target`. `names`: parameters to vary; by default those that move the output on their own."""
    names = names or influential(target, params.uncertain_names())
    rng = np.random.default_rng(SEED + 1)
    a, b, ab = sobol.saltelli_matrices(N_SOBOL, len(names), rng)
    f = lambda u: evaluate(target, u, names)  # noqa: E731
    f_a, f_b = f(a), f(b)
    f_ab = np.array([f(ab[i]) for i in range(len(names))])
    r = sobol.indices(f_a, f_b, f_ab)
    df = pd.DataFrame({"parameter": names, **{k: r[k] for k in r}}).sort_values("ST", ascending=False)
    df.to_csv(RESULTS / f"sobol_{name}.csv", index=False, float_format="%.4f")
    print(f"\nSobol {name} (N={N_SOBOL}, d={len(names)}): top 6 by total-order")
    print(df.head(6)[["parameter", "S1", "ST", "ST_lo", "ST_hi"]].round(3).to_string(index=False))
    return df


if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    print("== Monte Carlo"); monte_carlo()
    print("\n== Mounting-structure what-if"); sensitivity_mounting()
    for nm, tg in TARGETS.items():
        run_sobol(nm, tg)
