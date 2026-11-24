"""Tail sensitivity: which parameters drive the *bad* outcomes, not the average?

Sobol total-order indices are computed for three threshold-excess outputs (zero in the bulk, so the variance
comes from the tail):
  pv_tail    max(PV   - q90(PV),   0)   upper 10 % of the PV footprint
  wind_tail  max(wind - q90(wind), 0)   upper 10 % of the wind footprint
  gap_tail   max(q10(D) - D, 0)         D = PV - wind: the 10 % of runs where PV comes closest to (or beats) wind
and compared with the whole-distribution indices (results/sobol_*.csv).

Run:  .\\env\\Scripts\\python.exe src\\tail.py
Writes results/sobol_tail_*.csv and results/tail_vs_mean.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis  # noqa: E402
import model  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
analysis.N_SOBOL = 2 ** 14  # more base samples: the tail outputs are zero for 90 % of runs

mc = pd.read_csv(RESULTS / "mc_totals.csv") / 1000  # kg CO2e/kWh
Q = {"pv": mc.pv.quantile(0.90), "wind": mc.wind.quantile(0.90), "gap": (mc.pv - mc.wind).quantile(0.10)}

TAILS = {
    "tail_pv": ("pv", lambda p: np.maximum(np.asarray(model.totals(p)["pv"]) - Q["pv"], 0)),
    "tail_wind": ("wind", lambda p: np.maximum(np.asarray(model.totals(p)["wind"]) - Q["wind"], 0)),
    "tail_gap": ("pv_minus_wind",
                 lambda p: np.maximum(Q["gap"] - (np.asarray(model.totals(p)["pv"]) - np.asarray(model.totals(p)["wind"])), 0)),
}


def main() -> None:
    rows = []
    for name, (mean_target, fn) in TAILS.items():
        mean = pd.read_csv(RESULTS / f"sobol_{mean_target}.csv").set_index("parameter")
        # same parameter set as the whole-distribution analysis: one-at-a-time screening cannot reach the tail
        tail = analysis.run_sobol(name, fn, names=mean.index.tolist()).set_index("parameter")
        d = pd.DataFrame({"ST_whole": mean.ST, "ST_tail": tail.ST, "ST_tail_lo": tail.ST_lo, "ST_tail_hi": tail.ST_hi})
        d = d.dropna(subset=["ST_tail"])
        d["target"] = mean_target
        d["shift"] = d.ST_tail - d.ST_whole
        d["rank_whole"] = d.ST_whole.rank(ascending=False)
        d["rank_tail"] = d.ST_tail.rank(ascending=False)
        rows.append(d.reset_index())
        rho = spearmanr(d.ST_whole.fillna(0), d.ST_tail).statistic
        print(f"  {name}: Spearman(whole, tail) = {rho:.2f}")
    out = pd.concat(rows)
    out.to_csv(RESULTS / "tail_vs_mean.csv", index=False, float_format="%.4f")
    print("\nLargest changes of total-order index from whole distribution to tail:")
    for t, d in out.groupby("target"):
        d = d.reindex(d["shift"].abs().sort_values(ascending=False).index).head(4)
        print(f"  {t}: " + "; ".join(f"{r.parameter} {r.ST_whole:.2f}->{r.ST_tail:.2f}" for r in d.itertuples()))


if __name__ == "__main__":
    main()
