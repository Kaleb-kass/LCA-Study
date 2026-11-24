"""Eurostat: Italian wind and PV capacity and generation -> annual capacity factors.

Fetch (raw, immutable): JSON-stat files for Italy from the Eurostat dissemination API
  nrg_inf_epcrw  renewable electricity production capacities (MW)
  nrg_bal_peh    gross electricity production by fuel (GWh)
Process: tidy CSV + capacity factor per year
  CF_y = gross production_y / (mean(capacity_{y-1}, capacity_y) * hours_y)
  Capacity is taken as end-of-year capacity (to confirm in the Eurostat metadata), so the mid-year
  value is the mean of two consecutive year-ends. Production is gross, capacity is net maximum: the
  mismatch is small for wind/PV and is stated as a limitation.

Licence: Eurostat, CC BY 4.0 (https://ec.europa.eu/eurostat/en/help/copyright-notice). Changes to
the data must be stated: we derive capacity factors; Eurostat is not responsible for them.

Run:  .\\env\\Scripts\\python.exe src\\data\\eurostat.py
"""
import itertools
import json
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from manifest import PROCESSED, raw_dir, record  # noqa: E402
from units import hours_in_year  # noqa: E402

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{ds}"
DATASETS = {
    "nrg_inf_epcrw": {"geo": "IT", "unit": "MW", "plant_tec": "CAP_NET_ELC"},
    "nrg_bal_peh": {"geo": "IT", "unit": "GWH", "nrg_bal": "GEP"},
}
SIEC = {"RA300": "wind", "RA420": "solar_pv"}  # Eurostat SIEC codes
LICENCE = "CC BY 4.0 (Eurostat copyright notice); changes must be stated"
CITATION = "Eurostat, dataset {ds}, retrieved via the dissemination API"


def fetch() -> dict[str, Path]:
    out = {}
    d = raw_dir("eurostat")
    for ds, params in DATASETS.items():
        url = API.format(ds=ds)
        q = {**params, "format": "JSON", "lang": "EN", "siec": list(SIEC)}
        r = requests.get(url, params=q, timeout=120)
        r.raise_for_status()
        path = d / f"{ds}_IT.json"
        path.write_bytes(r.content)
        record(f"eurostat-{ds}", path, r.url, LICENCE, CITATION.format(ds=ds))
        out[ds] = path
        print(f"fetched {ds}: {len(r.content)/1e3:.0f} kB")
    return out


def jsonstat_to_frame(path: Path) -> pd.DataFrame:
    """Decode a JSON-stat 2.0 dataset into a long DataFrame (one row per non-missing value)."""
    d = json.loads(path.read_text(encoding="utf-8"))
    dims = d["id"]
    cats = []
    for k in dims:
        idx = d["dimension"][k]["category"]["index"]
        order = sorted(idx, key=idx.get) if isinstance(idx, dict) else idx
        cats.append(order)
    rows = []
    for flat, combo in enumerate(itertools.product(*cats)):
        v = d["value"].get(str(flat)) if isinstance(d["value"], dict) else d["value"][flat]
        if v is not None:
            rows.append({**dict(zip(dims, combo)), "value": v})
    return pd.DataFrame(rows)


def process(paths: dict[str, Path]) -> pd.DataFrame:
    cap = jsonstat_to_frame(paths["nrg_inf_epcrw"])
    gen = jsonstat_to_frame(paths["nrg_bal_peh"])
    cap = cap[cap.siec.isin(SIEC)][["siec", "time", "value"]].rename(columns={"value": "capacity_MW"})
    gen = gen[gen.siec.isin(SIEC)][["siec", "time", "value"]].rename(columns={"value": "gross_production_GWh"})
    df = cap.merge(gen, on=["siec", "time"], how="outer")
    df["year"] = df.time.astype(int)
    df["technology"] = df.siec.map(SIEC)
    df = df.sort_values(["technology", "year"]).drop(columns="time")
    df["capacity_mid_year_MW"] = df.groupby("technology").capacity_MW.transform(
        lambda s: (s + s.shift(1)) / 2)
    hours = df.year.map(hours_in_year)
    df["capacity_factor"] = df.gross_production_GWh * 1e3 / (df.capacity_mid_year_MW * hours)
    out = PROCESSED / "eurostat_it_capacity_factors.csv"
    df[["technology", "siec", "year", "capacity_MW", "capacity_mid_year_MW",
        "gross_production_GWh", "capacity_factor"]].to_csv(out, index=False, float_format="%.6g")
    print(f"wrote {out.name}: {len(df)} rows")
    return df


GAS_QUERIES = {
    "nrg_bal_c": {"geo": "IT", "siec": "G3000", "unit": "TJ", "nrg_bal": "TI_EHG_MAPE_E"},
    "nrg_bal_peh": {"geo": "IT", "siec": "G3000", "unit": "GWH", "nrg_bal": "GEP_MAPE"},
}


def fetch_gas() -> dict[str, Path]:
    """Gas input to, and gross output of, main-activity electricity-only plants (Italy)."""
    out, d = {}, raw_dir("eurostat")
    for ds, q in GAS_QUERIES.items():
        r = requests.get(API.format(ds=ds), params={**q, "format": "JSON", "lang": "EN"}, timeout=120)
        r.raise_for_status()
        path = d / f"{ds}_IT_gas.json"
        path.write_bytes(r.content)
        record(f"eurostat-{ds}-gas", path, r.url, LICENCE, CITATION.format(ds=ds))
        out[ds] = path
    return out


def process_gas(paths: dict[str, Path]) -> pd.DataFrame:
    """eta = gross electricity (GWh x 3.6 TJ/GWh) / gas input (TJ, net calorific value).

    Main-activity electricity-only plants burning gas in Italy are mostly CCGTs; CHP plants are
    excluded to avoid allocating fuel between heat and power. Gross (not net) output: plant
    self-consumption is not subtracted (stated limitation)."""
    fuel = jsonstat_to_frame(paths["nrg_bal_c"])[["time", "value"]].rename(columns={"value": "gas_input_TJ"})
    elec = jsonstat_to_frame(paths["nrg_bal_peh"])[["time", "value"]].rename(columns={"value": "gross_el_GWh"})
    df = fuel.merge(elec, on="time")
    df["year"] = df.time.astype(int)
    df["efficiency_gross"] = df.gross_el_GWh * 3.6 / df.gas_input_TJ
    df = df.drop(columns="time").sort_values("year")
    out = PROCESSED / "eurostat_it_gas_plant_efficiency.csv"
    df.to_csv(out, index=False, float_format="%.6g")
    print(f"wrote {out.name}: {len(df)} years")
    return df


if __name__ == "__main__":
    g = process_gas(fetch_gas())
    print(g.tail(12).round(3).to_string(index=False))
    df = process(fetch())
    print(df.dropna(subset=["capacity_factor"]).groupby("technology").capacity_factor
          .describe()[["count", "min", "50%", "max"]].round(3))
