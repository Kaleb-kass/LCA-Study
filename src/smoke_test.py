"""Smoke test: a toy two-process system with a hand-computable answer.

fuel:        1 kg fuel emits 0.10 kg CO2
electricity: 1 kWh needs 0.5 kg fuel and emits 0.20 kg CO2 directly
expected GWP of 1 kWh = 0.20 + 0.5 * 0.10 = 0.25 kg CO2-eq   (CF of CO2 = 1)

Then the CO2 emission of electricity is made lognormal (sigma = 0.1) and a
Monte Carlo run checks the uncertainty machinery:
expected mean = 0.05 + 0.20 * exp(0.1**2 / 2) = 0.2510
"""
import numpy as np

import lca_env  # noqa: F401  (must come before bw2data)
import bw2calc as bc
import bw2data as bd

PROJECT = "smoke-test"
if PROJECT in bd.projects:
    bd.projects.delete_project(PROJECT, delete_dir=True)
bd.projects.set_current(PROJECT)
lca_env.check_isolated()

bd.Database("biosphere").write(
    {("biosphere", "co2"): {"name": "Carbon dioxide", "type": "emission", "categories": ("air",), "unit": "kilogram"}}
)
bd.Database("toy").write(
    {
        ("toy", "fuel"): {
            "name": "fuel", "unit": "kilogram", "location": "IT",
            "exchanges": [
                {"input": ("toy", "fuel"), "amount": 1.0, "type": "production"},
                {"input": ("biosphere", "co2"), "amount": 0.10, "type": "biosphere"},
            ],
        },
        ("toy", "electricity"): {
            "name": "electricity", "unit": "kilowatt hour", "location": "IT",
            "exchanges": [
                {"input": ("toy", "electricity"), "amount": 1.0, "type": "production"},
                {"input": ("toy", "fuel"), "amount": 0.5, "type": "technosphere"},
                {"input": ("biosphere", "co2"), "amount": 0.20, "type": "biosphere",
                 "uncertainty type": 2, "loc": float(np.log(0.20)), "scale": 0.1},
            ],
        },
    }
)
method = bd.Method(("toy", "GWP100"))
method.register()
method.write([(("biosphere", "co2"), 1.0)])

act = bd.get_activity(("toy", "electricity"))

# 1) deterministic LCA
fu, data_objs, _ = bd.prepare_lca_inputs({act: 1}, method=("toy", "GWP100"))
lca = bc.LCA(fu, data_objs=data_objs)
lca.lci()
lca.lcia()
print(f"deterministic score: {lca.score:.6f} (expected 0.250000)")
assert abs(lca.score - 0.25) < 1e-9

# 2) Monte Carlo
mc = bc.LCA(fu, data_objs=data_objs, use_distributions=True)
mc.lci()
mc.lcia()
scores = []
for _ in range(2000):
    next(mc)
    scores.append(mc.score)
mean, sd = float(np.mean(scores)), float(np.std(scores))
expected = 0.05 + 0.20 * np.exp(0.1**2 / 2)
print(f"Monte Carlo (n=2000): mean {mean:.5f} (expected {expected:.5f}), sd {sd:.5f}")
assert abs(mean - expected) < 0.003

print("SMOKE TEST PASSED")
