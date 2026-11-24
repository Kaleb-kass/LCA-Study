"""Build the three systems in Brightway at central parameter values, run LCA, contribution analysis,
and verify against the NumPy model (model.py).

Background database: one activity per material/energy carrier, each emitting its emission factor
as CO2-equivalent (the open factors are already in CO2e, including methane where relevant).
Foreground database: the PV silicon chain, panel, mounting, BOS and the three electricity products.

Run:  .\\env\\Scripts\\python.exe src\\bw_models.py
Writes results/baseline_contributions.csv
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lca_env  # noqa: F401,E402  (must come before bw2data)
import bw2calc as bc  # noqa: E402
import bw2data as bd  # noqa: E402

import model  # noqa: E402
import params  # noqa: E402
from bw_foundation import BIOSPHERE, METHOD, PROJECT  # noqa: E402

BG, FG = "lca-study-background", "lca-study-foreground"
RESULTS = Path(__file__).resolve().parents[1] / "results"
CO2 = (BIOSPHERE, "co2_fossil")


def _act(db, code, name, unit, exchanges):
    return (db, code), {"name": name, "unit": unit, "location": "GLO",
                        "exchanges": [{"input": (db, code), "amount": 1.0, "type": "production"}, *exchanges]}


def _tech(code, amount, db=None):
    return {"input": (db or BG, code) if db is None or db == BG else (db, code), "amount": float(amount),
            "type": "technosphere"}


def build(p: dict) -> None:
    bd.projects.set_current(PROJECT)
    ef_gas_total = p["ef_gas_comb"] + p["ef_gas_upstream"]
    bg = dict([
        _act(BG, "steel", "steel, crude (worldsteel)", "kilogram", [{"input": CO2, "amount": p["ef_steel"], "type": "biosphere"}]),
        _act(BG, "aluminium", "aluminium (IAI)", "kilogram", [{"input": CO2, "amount": p["ef_aluminium"], "type": "biosphere"}]),
        _act(BG, "copper", "copper cathode (ICA)", "kilogram", [{"input": CO2, "amount": p["ef_copper"], "type": "biosphere"}]),
        _act(BG, "concrete", "concrete C30/37", "cubic meter", [{"input": CO2, "amount": p["ef_concrete"], "type": "biosphere"}]),
        _act(BG, "glass", "flat/solar glass", "kilogram", [{"input": CO2, "amount": p["ef_glass"], "type": "biosphere"}]),
        _act(BG, "glass_fibre", "glass fibre", "kilogram", [{"input": CO2, "amount": p["ef_glass_fibre"], "type": "biosphere"}]),
        _act(BG, "polymer", "polymers (generic)", "kilogram", [{"input": CO2, "amount": p["ef_polymer"], "type": "biosphere"}]),
        _act(BG, "elec_cn", "electricity, grid, China (Ember, life cycle)", "kilowatt hour", [{"input": CO2, "amount": p["grid_cn"], "type": "biosphere"}]),
        _act(BG, "gas_supply", "natural gas supply chain (IEA)", "megajoule", [{"input": CO2, "amount": p["ef_gas_upstream"], "type": "biosphere"}]),
        _act(BG, "gas_burned", "natural gas, combustion", "megajoule",
             [{"input": CO2, "amount": p["ef_gas_comb"], "type": "biosphere"}, _tech("gas_supply", 1.0)]),
    ])
    if BG in bd.databases:
        bd.Database(BG).delete(warn=False)
    bd.Database(BG).write(bg)

    ch = model.pv_chain(p)
    kwp = p["module_power"]
    L, d = p["lifetime_pv"], p["degradation"]
    pv_kwh_per_m2 = kwp * p["irradiation"] * p["performance_ratio"] * (L - d * L ** 2 / 2)
    m = model._wind_materials(p)
    wind_kwh_per_mw = p["cf_wind"] * model.HOURS_PER_YEAR * p["lifetime_wind"] * 1000
    up = 1 + p["uplift_wind"]
    t = lambda code, amt: {"input": (FG, code), "amount": float(amt), "type": "technosphere"}  # noqa: E731
    b = lambda code, amt: _tech(code, amt)  # noqa: E731

    fg = dict([
        # --- PV silicon chain (amounts per unit of each product) ---
        _act(FG, "mgsi", "MG-silicon, CN", "kilogram",
             [b("elec_cn", p["elec_mgsi"]), {"input": CO2, "amount": p["co2_mgsi"], "type": "biosphere"}]),
        _act(FG, "sogsi", "solar-grade silicon, CN", "kilogram",
             [t("mgsi", p["mgsi_per_sogsi"]), b("elec_cn", p["elec_sogsi"]), b("gas_burned", p["heat_sogsi"])]),
        _act(FG, "ingot", "CZ mono-Si ingot, CN", "kilogram",
             [t("sogsi", model.SOG_PER_INGOT), b("elec_cn", p["elec_ingot"]), b("gas_burned", p["gas_ingot"])]),
        _act(FG, "wafer", "mono-Si wafer, CN", "square meter",
             [t("ingot", p["si_per_wafer"]), b("elec_cn", p["elec_wafer"])]),
        _act(FG, "cell", "mono-Si cell, CN", "square meter",
             [t("wafer", p["wafer_per_cell"]), b("elec_cn", p["elec_cell"])]),
        _act(FG, "panel", "mono-Si panel, CN", "square meter",
             [t("cell", p["cell_per_panel"]), b("elec_cn", p["elec_panel"]), b("glass", p["glass_panel"]),
              b("aluminium", p["al_panel"]), b("copper", p["cu_panel"]), b("polymer", p["polymer_panel"])]),
        _act(FG, "mounting", "open-ground mounting structure", "square meter",
             [b("steel", p["steel_mount"]), b("concrete", p["concrete_mount"])]),
        _act(FG, "bos", "inverter + transformer + cabling, utility", "kilowatt",
             [b("steel", p["steel_inverter"] * p["inverter_replacement"]),
              b("aluminium", p["al_inverter"] * p["inverter_replacement"]),
              b("copper", p["cu_inverter"] * p["inverter_replacement"] + p["cu_cable"]),
              b("polymer", p["polymer_cable"])]),
        _act(FG, "pv_kwh", "electricity, utility PV, Italy", "kilowatt hour",
             [t("panel", 1 / pv_kwh_per_m2), t("mounting", 1 / pv_kwh_per_m2), t("bos", kwp / pv_kwh_per_m2)]),
        # --- Wind ---
        _act(FG, "wind_plant", "onshore wind plant, per MW (Vestas average)", "unit",
             [b("steel", m["steel"] * up), b("concrete", m["concrete"] / 1000 / p["concrete_density"] * up),
              b("glass_fibre", m["glass_fibre"] * up), b("polymer", m["polymer"] * up),
              b("aluminium", m["aluminium"] * up), b("copper", m["copper"] * up)]),
        _act(FG, "wind_kwh", "electricity, onshore wind, Italy", "kilowatt hour",
             [t("wind_plant", 1 / wind_kwh_per_mw)]),
        # --- Gas ---
        _act(FG, "gas_kwh", "electricity, natural gas CCGT, Italy", "kilowatt hour",
             [b("gas_burned", model.MJ_PER_KWH / p["eta_gas"])]),
    ])
    if FG in bd.databases:
        bd.Database(FG).delete(warn=False)
    bd.Database(FG).write(fg)


def run(p: dict) -> pd.DataFrame:
    rows = []
    for system, code in [("gas", "gas_kwh"), ("wind", "wind_kwh"), ("pv", "pv_kwh")]:
        act = bd.get_activity((FG, code))
        fu, objs, _ = bd.prepare_lca_inputs({act: 1}, method=METHOD)
        lca = bc.LCA(fu, data_objs=objs)
        lca.lci()
        lca.lcia()
        # contribution by background activity (direct CO2e of each process, summed over the supply chain)
        char = lca.characterized_inventory.sum(axis=0).A1
        for (key, idx) in lca.dicts.activity.items():
            if abs(char[idx]) > 1e-9 * abs(lca.score):
                a = bd.get_activity(key)
                rows.append({"system": system, "process": a["name"], "database": a["database"],
                             "kg_CO2e_per_kWh": char[idx]})
        np_total = model.totals(p)[system]
        assert abs(lca.score - np_total) < 1e-9 * max(1, np_total), (system, lca.score, np_total)
        print(f"{system:5s} Brightway {lca.score*1000:9.3f} g/kWh | NumPy {np_total*1000:9.3f} g/kWh | match OK")
    return pd.DataFrame(rows)


def verify_random(n: int = 3, seed: int = 1) -> None:
    """Rebuild Brightway at n random parameter sets and check it matches NumPy each time."""
    import numpy as np

    s = params.sample(n, np.random.default_rng(seed))
    for i in range(n):
        build({k: (v[i] if v is not None else None) for k, v in s.items()})
        pi = {k: v[i] for k, v in s.items()}
        for system, code in [("gas", "gas_kwh"), ("wind", "wind_kwh"), ("pv", "pv_kwh")]:
            fu, objs, _ = bd.prepare_lca_inputs({bd.get_activity((FG, code)): 1}, method=METHOD)
            lca = bc.LCA(fu, data_objs=objs)
            lca.lci()
            lca.lcia()
            ref = model.totals(pi)[system]
            assert abs(lca.score - ref) < 1e-9 * max(1, ref), (i, system, lca.score, ref)
    print(f"random-sample verification OK ({n} parameter sets x 3 systems)")


if __name__ == "__main__":
    c = params.central()
    build(c)
    lca_env.check_isolated()
    verify_random()
    build(c)
    df = run(c)
    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / "baseline_contributions.csv"
    df.sort_values(["system", "kg_CO2e_per_kWh"], ascending=[True, False]).to_csv(out, index=False, float_format="%.6g")
    print(f"wrote {out.relative_to(RESULTS.parent)}")
