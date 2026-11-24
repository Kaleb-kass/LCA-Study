"""Create the Brightway project, a minimal project-owned biosphere, and the GWP100 (IPCC AR6) method.

We do not use bw2io's default biosphere (derived from ecoinvent's elementary-flow list). Climate change
only needs a handful of greenhouse gases, so the project defines them itself.

Run:  .\\env\\Scripts\\python.exe src\\bw_foundation.py
Re-running rebuilds the biosphere and the method from data/processed/gwp100_ar6.csv.
"""
from pathlib import Path

import pandas as pd

import lca_env  # noqa: F401  (must come before bw2data)
import bw2calc as bc
import bw2data as bd

PROJECT = "lca-study"
BIOSPHERE = "lca-study-biosphere"
METHOD = ("lca-study", "IPCC AR6", "GWP100")
GWP_CSV = Path(__file__).resolve().parents[1] / "data" / "processed" / "gwp100_ar6.csv"


def load_gwp() -> pd.DataFrame:
    return pd.read_csv(GWP_CSV, comment="#")


def build() -> None:
    bd.projects.set_current(PROJECT)
    lca_env.check_isolated()
    gwp = load_gwp()

    bd.Database(BIOSPHERE).write({
        (BIOSPHERE, r.code): {
            "name": r.name, "formula": r.formula, "unit": "kilogram",
            "type": "emission", "categories": ("air",),
        }
        for r in gwp.itertuples()
    })
    method = bd.Method(METHOD)
    if method.registered:
        method.deregister()
    method.register(unit="kg CO2-eq", description=f"GWP100, IPCC AR6, from {GWP_CSV.name}")
    method.write([((BIOSPHERE, r.code), float(r.gwp100)) for r in gwp.itertuples()])
    print(f"biosphere '{BIOSPHERE}': {len(gwp)} flows | method {METHOD}: {len(gwp)} factors")


def self_test() -> None:
    """1 kg of every gas from one dummy process must score exactly the sum of the GWP100 factors."""
    gwp = load_gwp()
    db = bd.Database("_selftest")
    db.write({("_selftest", "dummy"): {
        "name": "dummy", "unit": "unit", "exchanges": [
            {"input": ("_selftest", "dummy"), "amount": 1.0, "type": "production"},
            *[{"input": (BIOSPHERE, c), "amount": 1.0, "type": "biosphere"} for c in gwp.code],
        ]}})
    fu, objs, _ = bd.prepare_lca_inputs({bd.get_activity(("_selftest", "dummy")): 1}, method=METHOD)
    lca = bc.LCA(fu, data_objs=objs)
    lca.lci()
    lca.lcia()
    expected = float(gwp.gwp100.sum())
    db.delete(warn=False)
    del bd.databases["_selftest"]
    assert abs(lca.score - expected) < 1e-6, (lca.score, expected)
    print(f"self-test OK: score {lca.score:.1f} = sum of factors {expected:.1f}")


if __name__ == "__main__":
    build()
    self_test()
