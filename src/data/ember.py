"""Ember yearly electricity data: grid CO2 intensity of PV-manufacturing countries.

Fetch (raw, immutable): Ember 'Yearly electricity data - Global' CSV.
Process: CO2 intensity of total generation (gCO2e/kWh) per year for the countries that matter for
PV manufacturing, plus Italy and the world for reference.
Note: whether Ember's intensity is direct combustion only or life cycle must be confirmed in its
methodology before the values are used as background factors.

Licence: CC BY 4.0 (https://ember-energy.org/creative-commons/).

Run:  .\\env\\Scripts\\python.exe src\\data\\ember.py
"""
import sys
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from manifest import PROCESSED, raw_dir, record  # noqa: E402

URL = "https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv"
AREAS = ["China", "Italy", "World", "Germany", "Malaysia", "Viet Nam", "India", "United States"]


def fetch() -> Path:
    path = raw_dir("ember") / "release_generation_yearly_global.csv"
    with requests.get(URL, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    record("ember-yearly-global", path, URL, "CC BY 4.0 (Ember Creative Commons page)",
           "Ember, Yearly electricity data (global)", "Last-Modified header 2026-11-17")
    print(f"fetched {path.name}: {path.stat().st_size/1e6:.1f} MB")
    return path


def process(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    # Wide format (2026): overall intensity sits on the 'Total generation' row of each area and year.
    sel = df[df["Area"].isin(AREAS) & (df["Electricity source"] == "Total generation")]
    out = (sel[["Area", "Year", "Emissions intensity (gCO2e/kWh)", "Generation (TWh)"]]
           .rename(columns={"Area": "area", "Year": "year",
                            "Emissions intensity (gCO2e/kWh)": "intensity_gCO2e_per_kWh",
                            "Generation (TWh)": "generation_TWh"})
           .sort_values(["area", "year"]))
    missing = set(AREAS) - set(out.area)
    if missing:
        raise ValueError(f"areas not found in Ember file: {missing}")
    dst = PROCESSED / "ember_grid_co2_intensity.csv"
    out.to_csv(dst, index=False)
    print(f"wrote {dst.name}: {len(out)} rows")
    return out


if __name__ == "__main__":
    existing = sorted((raw_dir("ember")).glob("release_generation_yearly_global.csv"))
    out = process(existing[0] if "--no-fetch" in sys.argv and existing else fetch())
    print(out.pivot(index="year", columns="area", values="intensity_gCO2e_per_kWh").tail(6).round(0).to_string())
