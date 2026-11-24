"""Export everything the interactive explorer needs into figures/explorer_data.js.

The explorer (figures/explorer.html) re-implements the three model equations in JavaScript for the
what-if sliders. It checks itself on load against the Python central results exported here.

Run:  .\\env\\Scripts\\python.exe src\\export_explorer.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402
import params  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def slider_range(r):
    """Slider bounds = the parameter's own distribution (empirical: observed min/max)."""
    d = r.distribution
    if d == "uniform":
        return [r.p1, r.p2]
    if d == "triangular":
        return [r.p1, r.p3]
    if d == "lognormal":
        return [r.p1 / r.p2, r.p1 * r.p2]  # 95% interval
    if d == "empirical":
        v = params._read_data(r.data)
        return [float(np.min(v)), float(np.max(v))]
    return None


def main():
    c = params.central()
    table = params.load_table().set_index("name")
    sliders = ["cf_wind", "lifetime_wind", "ef_steel", "steel_mount", "performance_ratio", "lifetime_pv",
               "grid_cn", "eta_gas", "ef_gas_upstream", "irradiation"]
    v = model.vestas_per_mw()
    mats = {m: float(v[f"{m}_kg_per_MW"].mean()) for m in
            ["steel", "aluminium", "copper", "polymer", "glass_fibre", "concrete"]}
    pv = pd.read_csv(ROOT / "data/processed/pvgis_it_yield.csv")
    mc = pd.read_csv(RES / "mc_totals.csv").sample(4000, random_state=0)
    sob = {t: pd.read_csv(RES / f"sobol_{t}.csv")[["parameter", "S1", "ST", "ST_lo", "ST_hi"]].round(4)
           .to_dict(orient="list") for t in ("gas", "wind", "pv", "pv_minus_wind")}
    bench = pd.read_csv(RES / "benchmark_ipcc.csv").set_index("system")
    summary = pd.read_csv(RES / "mc_summary.csv").set_index("system")
    comp = pd.read_csv(RES / "mc_comparison.csv").set_index("comparison").probability
    data = {
        "central": {k: (None if val is None else float(val)) for k, val in c.items()},
        "windMaterialsPerMW": mats,
        "check": {k: float(val) * 1000 for k, val in model.totals(c).items()},
        "sliders": {s: {"range": slider_range(table.loc[s]), "unit": table.loc[s, "unit"],
                        "source": table.loc[s, "source"]} for s in sliders},
        "pvgis": {"lat": pv.lat.tolist(), "lon": pv.lon.tolist(), "region": pv.region.tolist(),
                  "irr": pv.irradiation_kWh_per_m2.round(1).tolist()},
        "mc": {k: mc[k].round(2).tolist() for k in ("gas", "wind", "pv")},
        "summary": summary.round(2).to_dict(orient="index"),
        "pWindLtPv": float(comp["P(wind < pv)"]),
        "sobol": sob,
        "ipcc": bench[["ipcc_min", "ipcc_median", "ipcc_max"]].to_dict(orient="index"),
        "sogPerIngot": model.SOG_PER_INGOT,
    }
    xai_path = RES / "xai_shares.csv"
    if xai_path.exists():
        x = pd.read_csv(xai_path)
        x = x[(x.model == "gradient boosting") & (x.n_train == 1000)]
        data["xai"] = {}
        for t, d in x.groupby("target"):
            w = d.pivot(index="parameter", columns="method", values="share")
            w["exact"] = d.drop_duplicates("parameter").set_index("parameter").exact_ST_share
            w = w.sort_values("exact", ascending=False).head(8)
            data["xai"][t] = {"parameter": w.index.tolist(), **{c: w[c].round(4).tolist() for c in w.columns}}
        s = pd.read_csv(RES / "xai_summary.csv")
        s = s[(s.model == "gradient boosting") & (s.n_train == 1000)]
        data["xaiSummary"] = s[["target", "method", "spearman", "max_abs_share_error"]].round(3).to_dict(orient="records")
    canc = pd.read_csv(RES / "cancellation.csv")
    shared = canc[canc.shared].sort_values("sharing_factor_R")
    ij = pd.read_csv(RES / "independent_vs_joint.csv")
    data["cancel"] = {
        "parameter": shared.parameter.tolist(), "R": shared.sharing_factor_R.round(4).tolist(),
        "sdJoint": float(ij.iloc[0]["sd_pv_minus_wind"]), "sdInd": float(ij.iloc[1]["sd_pv_minus_wind"]),
        "pJoint": float(ij.iloc[0]["P(wind < PV)"]), "pInd": float(ij.iloc[1]["P(wind < PV)"]),
    }
    out = ROOT / "figures" / "explorer_data.js"
    out.write_text("window.LCA_DATA = " + json.dumps(data, allow_nan=False) + ";\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size/1e3:.0f} kB)")


if __name__ == "__main__":
    main()
