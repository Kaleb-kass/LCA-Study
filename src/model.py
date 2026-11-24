"""Vectorised parametric models: kg CO2e per kWh delivered to the grid, by contribution.

Each function takes a dict of parameter arrays (or scalars) from params.py and returns a dict of
contributions (kg CO2e/kWh) whose sum is the total. Equations: docs/methodology.md, section 2.
The same equations are built in Brightway (bw_models.py), and the two must agree.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MJ_PER_KWH = 3.6
HOURS_PER_YEAR = 8760
SOG_PER_INGOT = 1.0  # kg solar-grade Si per kg CZ ingot, IEA PVPS 2020 Table 9 (losses accounted upstream)


@lru_cache(maxsize=1)
def vestas_per_mw() -> pd.DataFrame:
    """Material mass per MW (kg/MW) for each Vestas plant, plus reference data."""
    df = pd.read_csv(ROOT / "data/processed/transcriptions/vestas_plants.csv", comment="#")
    for m in ["steel", "aluminium", "copper", "polymer", "glass_fibre", "concrete"]:
        df[f"{m}_kg_per_MW"] = df[f"{m}_t"] * 1000 / df.plant_MW
    return df


def gas(p: dict) -> dict:
    fuel_per_kwh = MJ_PER_KWH / p["eta_gas"]
    return {
        "combustion": fuel_per_kwh * p["ef_gas_comb"],
        "gas supply chain": fuel_per_kwh * p["ef_gas_upstream"],
    }


def _wind_materials(p: dict) -> dict:
    """kg per MW of each material: one plant per run, or the mean of all plants (central case)."""
    v = vestas_per_mw()
    cols = ["steel", "aluminium", "copper", "polymer", "glass_fibre", "concrete"]
    idx = p.get("wind_model")
    if idx is None:
        return {m: float(v[f"{m}_kg_per_MW"].mean()) for m in cols}
    idx = np.asarray(idx, dtype=int)
    return {m: v[f"{m}_kg_per_MW"].to_numpy()[idx] for m in cols}


def wind(p: dict) -> dict:
    m = _wind_materials(p)
    kwh_per_mw = p["cf_wind"] * HOURS_PER_YEAR * p["lifetime_wind"] * 1000
    up = 1 + p["om_share_wind"]
    c = {
        "steel": m["steel"] * p["ef_steel"],
        "concrete": m["concrete"] / 1000 / p["concrete_density"] * p["ef_concrete"],
        "glass fibre": m["glass_fibre"] * p["ef_glass_fibre"],
        "polymers": m["polymer"] * p["ef_polymer"],
        "aluminium": m["aluminium"] * p["ef_aluminium"],
        "copper": m["copper"] * p["ef_copper"],
    }
    return {k: v * up / kwh_per_mw for k, v in c.items()}


def pv_chain(p: dict) -> dict:
    """Silicon chain per m2 of panel: masses/areas and energy inputs."""
    cell = p["cell_per_panel"]
    wafer = cell * p["wafer_per_cell"]
    ingot = wafer * p["si_per_wafer"]
    sog = ingot * SOG_PER_INGOT
    mgsi = sog * p["mgsi_per_sogsi"]
    elec = (mgsi * p["elec_mgsi"] + sog * p["elec_sogsi"] + ingot * p["elec_ingot"]
            + wafer * p["elec_wafer"] + cell * p["elec_cell"] + p["elec_panel"])
    gas_mj = sog * p["heat_sogsi"] + ingot * p["gas_ingot"]
    return {"cell": cell, "wafer": wafer, "ingot": ingot, "sog": sog, "mgsi": mgsi,
            "elec_kWh": elec, "gas_MJ": gas_mj}


def pv(p: dict) -> dict:
    ch = pv_chain(p)
    ef_gas = p["ef_gas_comb"] + p["ef_gas_upstream"]
    kwp = p["module_power"]                       # kWp per m2 panel
    L, d = p["lifetime_pv"], p["degradation"]
    kwh_per_m2 = kwp * p["irradiation"] * p["performance_ratio"] * (L - d * L ** 2 / 2)
    bos_per_kwp = ((p["steel_inverter"] * p["ef_steel"] + p["al_inverter"] * p["ef_aluminium"]
                    + p["cu_inverter"] * p["ef_copper"]) * p["inverter_replacement"]
                   + p["cu_cable"] * p["ef_copper"] + p["polymer_cable"] * p["ef_polymer"])
    c = {
        "Si chain electricity (CN grid)": ch["elec_kWh"] * p["grid_cn"],
        "Si chain heat (natural gas)": ch["gas_MJ"] * ef_gas,
        "MG-Si process CO2": ch["mgsi"] * p["co2_mgsi"],
        "panel glass": p["glass_panel"] * p["ef_glass"],
        "panel frame (aluminium)": p["al_panel"] * p["ef_aluminium"],
        "panel copper + polymers": p["cu_panel"] * p["ef_copper"] + p["polymer_panel"] * p["ef_polymer"],
        "mounting structure": p["steel_mount"] * p["ef_steel"] + p["concrete_mount"] * p["ef_concrete"],
        "inverter + cabling": bos_per_kwp * kwp,
    }
    return {k: v / kwh_per_m2 for k, v in c.items()}


SYSTEMS = {"gas": gas, "wind": wind, "pv": pv}


def totals(p: dict) -> dict:
    """Total kg CO2e/kWh per system."""
    return {s: sum(f(p).values()) for s, f in SYSTEMS.items()}
