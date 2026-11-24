"""A first-order rule for when a shared parameter cancels in a comparison, tested against exact Sobol.

For systems A and B that both depend on parameter theta_i (independent inputs, small variations), with local
sensitivities a_i = dA/dtheta_i and b_i = dB/dtheta_i and standard deviation sigma_i:
    variance contribution if A and B drew theta_i INDEPENDENTLY :  (a_i^2 + b_i^2) sigma_i^2
    variance contribution if they SHARE one draw (joint sampling) :  (a_i - b_i)^2 sigma_i^2
so the sharing factor   R_i = (a_i - b_i)^2 / (a_i^2 + b_i^2)
is 0 for perfect cancellation (equal absolute sensitivities), 1 when sharing makes no difference (b_i = 0, an
unshared parameter) and up to 2 when the sensitivities have opposite signs (sharing amplifies).
The linearised share of the difference's variance is  (a_i - b_i)^2 sigma_i^2 / sum_j (a_j - b_j)^2 sigma_j^2,
compared here with the exact first-order Sobol index of PV - wind.

Also compares the Monte Carlo with joint vs independent sampling of the two systems (how much does ignoring the
sharing change the comparison?).

Run:  .\\env\\Scripts\\python.exe src\\cancellation.py
Writes results/cancellation.csv, results/independent_vs_joint.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis  # noqa: E402
import model  # noqa: E402
import params  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"


def local_sensitivities(c: dict, names: list[str], rel: float = 1e-3) -> dict:
    """Central finite differences of PV and wind (g CO2e/kWh per unit of parameter) at central values."""
    out = {}
    for nm in names:
        v = c[nm]
        if v is None or v == 0:
            continue
        h = abs(v) * rel
        up, dn = dict(c, **{nm: v + h}), dict(c, **{nm: v - h})
        tu, td = model.totals(up), model.totals(dn)
        out[nm] = {s: float(tu[s] - td[s]) / (2 * h) * 1000 for s in ("pv", "wind")}
    return out


def main() -> None:
    c = params.central()
    names = [n for n in params.uncertain_names() if n != "wind_model"]
    s = params.sample(100_000, np.random.default_rng(analysis.SEED))
    sens = local_sensitivities(c, names)
    rows = []
    for nm, d in sens.items():
        a, b, sd = d["pv"], d["wind"], float(np.std(s[nm]))
        rows.append({"parameter": nm, "a_pv": a, "b_wind": b, "sigma": sd,
                     "var_pv": a * a * sd * sd, "var_wind": b * b * sd * sd, "var_diff": (a - b) ** 2 * sd * sd,
                     "sharing_factor_R": (a - b) ** 2 / (a * a + b * b) if (a or b) else np.nan})
    df = pd.DataFrame(rows)
    for col in ("pv", "wind", "diff"):
        df[f"lin_share_{col}"] = df[f"var_{col}"] / df[f"var_{col}"].sum()
    exact = {t: pd.read_csv(RESULTS / f"sobol_{t}.csv").set_index("parameter") for t in ("pv", "wind", "pv_minus_wind")}
    for t, key in (("pv", "pv"), ("wind", "wind"), ("pv_minus_wind", "diff")):
        df[f"S1_exact_{key}"] = df.parameter.map(exact[t].S1)
        df[f"ST_exact_{key}"] = df.parameter.map(exact[t].ST)
    shared = df[(df.a_pv.abs() > 0) & (df.b_wind.abs() > 0)].copy()
    df["shared"] = df.parameter.isin(shared.parameter)
    df = df.sort_values("lin_share_diff", ascending=False)
    df.to_csv(RESULTS / "cancellation.csv", index=False, float_format="%.5g")

    show = df[df.shared | (df.lin_share_diff > 0.02)].head(12)
    print("Shared parameters and the largest drivers of the difference "
          "(R = sharing factor; linearised vs exact first-order share of the PV-wind variance):")
    print(show[["parameter", "shared", "sharing_factor_R", "lin_share_pv", "lin_share_wind", "lin_share_diff",
                "S1_exact_diff"]].round(3).to_string(index=False))
    ok = df.dropna(subset=["S1_exact_diff"])
    print(f"\nLinearised vs exact S1 of PV-wind: Spearman rho = {spearmanr(ok.lin_share_diff, ok.S1_exact_diff).statistic:.2f}, "
          f"max abs error = {np.max(np.abs(ok.lin_share_diff - ok.S1_exact_diff.clip(lower=0))):.2f}")
    sh = df[df.shared]
    print("Shared-parameter sharing factors R:", dict(zip(sh.parameter, sh.sharing_factor_R.round(3))))

    # joint vs independent sampling of the two systems
    n = analysis.N_MC
    s1 = params.sample(n, np.random.default_rng(analysis.SEED))
    s2 = params.sample(n, np.random.default_rng(analysis.SEED + 7))
    pv, wind_j = np.asarray(model.totals(s1)["pv"]) * 1000, np.asarray(model.totals(s1)["wind"]) * 1000
    wind_i = np.asarray(model.totals(s2)["wind"]) * 1000
    out = []
    for name, w in (("joint (shared draws)", wind_j), ("independent (separate draws)", wind_i)):
        d = pv - w
        out.append({"sampling": name, "sd_pv_minus_wind": d.std(), "p2.5": np.percentile(d, 2.5),
                    "p97.5": np.percentile(d, 97.5), "P(wind < PV)": float(np.mean(w < pv)),
                    "corr_pv_wind": float(np.corrcoef(pv, w)[0, 1])})
    o = pd.DataFrame(out)
    o.to_csv(RESULTS / "independent_vs_joint.csv", index=False, float_format="%.4g")
    print("\n" + o.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
