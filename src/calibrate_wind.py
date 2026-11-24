"""Calibrate the wind 'non-material burdens' uplift on the three public Vestas LCAs.

For each plant, run our wind equation with uplift = 0, the plant's own capacity factor and 20-yr
lifetime, and the central open emission factors. Compare with Vestas' result without the end-of-life
credit (manufacture + setup + operation; we use the cut-off approach):
    uplift = Vestas / ours - 1
Leave-one-out check: predict each plant with the mean uplift of the other two.

Run:  .\\env\\Scripts\\python.exe src\\calibrate_wind.py
Writes data/processed/wind_uplift.csv and results/wind_calibration.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402
import params  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> pd.DataFrame:
    c = params.central(skip=("uplift_wind",))
    v = model.vestas_per_mw()
    rows = []
    for i, r in v.iterrows():
        cf = r.aep_MWh_per_turbine / (r.plant_MW / r.n_turbines * model.HOURS_PER_YEAR)
        p = dict(c, wind_model=np.array([i]), lifetime_wind=r.lifetime_yr, cf_wind=cf, uplift_wind=0.0)
        ours = float(np.squeeze(sum(model.wind(p).values()))) * 1000
        vestas = r.gwp_manufacture_g + r.gwp_setup_g + r.gwp_operation_g
        rows.append({"model": r.model, "capacity_factor": cf, "ours_materials_only_g": ours,
                     "vestas_without_EoL_credit_g": vestas, "uplift": vestas / ours - 1})
    df = pd.DataFrame(rows)
    loo = []
    for i in range(len(df)):
        u = df.uplift.drop(i).mean()
        pred = df.ours_materials_only_g[i] * (1 + u)
        loo.append(pred / df.vestas_without_EoL_credit_g[i] - 1)
    df["loo_prediction_error"] = loo
    df[["model", "uplift"]].to_csv(ROOT / "data/processed/wind_uplift.csv", index=False, float_format="%.5f")
    (ROOT / "results").mkdir(exist_ok=True)
    df.to_csv(ROOT / "results/wind_calibration.csv", index=False, float_format="%.4g")
    print(df.round(3).to_string(index=False))
    return df


if __name__ == "__main__":
    main()
