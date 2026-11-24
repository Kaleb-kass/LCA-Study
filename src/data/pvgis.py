"""PVGIS 5.3: specific yield of ground-mounted crystalline-silicon PV across Italy.

Fetch (raw, immutable):
  1. EU GISCO NUTS-2 (2021, 1:20M) region polygons, to place sample points inside Italy and tag regions.
  2. PVGIS 'PVcalc' for every point of a regular 0.25-degree grid that falls inside an Italian region:
     1 kWp, free-standing, optimal tilt and azimuth, crystalline Si, **loss = 0**.
     System losses are NOT taken from PVGIS defaults: they are an uncertain parameter of our model,
     applied later as  yield = E_y(loss=0) * (1 - system_loss).
Process: one row per point (region, yield, irradiation, inter-annual SD, optimal angles).

Licences: PVGIS/JRC - Commission reuse policy, attribution. GISCO boundaries - (c) EuroGeographics for
the administrative boundaries (terms to confirm on the GISCO site).

Run:  .\\env\\Scripts\\python.exe src\\data\\pvgis.py      (about 5 minutes; polite rate of ~3 requests/s)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from manifest import PROCESSED, raw_dir, record  # noqa: E402

NUTS_URL = ("https://gisco-services.ec.europa.eu/distribution/v2/nuts/geojson/"
            "NUTS_RG_20M_2021_4326_LEVL_2.geojson")
PVGIS_URL = "https://re.jrc.ec.europa.eu/api/v5_3/PVcalc"
STEP_DEG = 0.25   # sampling resolution (design choice; about 28 km x 20 km in Italy)
PVGIS_PARAMS = {"peakpower": 1, "loss": 0, "mountingplace": "free", "optimalangles": 1,
                "pvtechchoice": "crystSi", "outputformat": "json"}


def _in_ring(x, y, ring) -> bool:
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def _in_geometry(x, y, geom) -> bool:
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    for poly in polys:
        outer, holes = poly[0], poly[1:]
        if _in_ring(x, y, outer) and not any(_in_ring(x, y, h) for h in holes):
            return True
    return False


def grid_points(nuts_path: Path) -> list[dict]:
    feats = [f for f in json.loads(nuts_path.read_text(encoding="utf-8"))["features"]
             if f["properties"]["CNTR_CODE"] == "IT"]
    coords = []
    for f in feats:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        coords += [pt for poly in polys for pt in poly[0]]
    lon_min, lat_min = np.min(coords, axis=0)
    lon_max, lat_max = np.max(coords, axis=0)
    pts = []
    for lat in np.arange(np.floor(lat_min / STEP_DEG) * STEP_DEG, lat_max, STEP_DEG):
        for lon in np.arange(np.floor(lon_min / STEP_DEG) * STEP_DEG, lon_max, STEP_DEG):
            for f in feats:
                if _in_geometry(lon, lat, f["geometry"]):
                    pts.append({"lat": round(float(lat), 4), "lon": round(float(lon), 4),
                                "nuts2": f["properties"]["NUTS_ID"],
                                "region": f["properties"]["NAME_LATN"]})
                    break
    return pts


def fetch() -> Path:
    d = raw_dir("pvgis")
    nuts_path = d / "NUTS_RG_20M_2021_4326_LEVL_2.geojson"
    r = requests.get(NUTS_URL, timeout=120)
    r.raise_for_status()
    nuts_path.write_bytes(r.content)
    record("gisco-nuts2-2021", nuts_path, NUTS_URL,
           "(c) EuroGeographics for the administrative boundaries; GISCO terms (to confirm)",
           "Eurostat GISCO, NUTS 2021, 1:20 million, level 2")

    pts = grid_points(nuts_path)
    print(f"{len(pts)} grid points inside Italian NUTS-2 regions")
    out = d / "pvcalc_responses.jsonl"
    session = requests.Session()
    with open(out, "w", encoding="utf-8") as f:
        for i, p in enumerate(pts, 1):
            for attempt in range(3):
                resp = session.get(PVGIS_URL, params={**PVGIS_PARAMS, "lat": p["lat"], "lon": p["lon"]},
                                   timeout=60)
                if resp.status_code != 429:
                    break
                time.sleep(5 * (attempt + 1))
            f.write(json.dumps({"point": p, "status": resp.status_code,
                                "body": resp.json() if resp.headers.get("content-type", "").startswith(
                                    "application/json") else resp.text[:300]}) + "\n")
            time.sleep(0.3)
            if i % 100 == 0:
                print(f"  {i}/{len(pts)}")
    record("pvgis-5.3-pvcalc", out, PVGIS_URL + "?" + "&".join(f"{k}={v}" for k, v in PVGIS_PARAMS.items()),
           "JRC/Commission reuse policy, attribution required",
           "European Commission JRC, PVGIS 5.3, PVcalc non-interactive service",
           f"{len(pts)} points, {STEP_DEG}-degree grid, loss=0")
    return out


def process(jsonl: Path) -> pd.DataFrame:
    rows, failed = [], []
    for line in jsonl.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        if rec["status"] != 200:
            failed.append((rec["point"], rec["status"], str(rec["body"])[:80]))
            continue
        b = rec["body"]
        fx, tot = b["inputs"]["mounting_system"]["fixed"], b["outputs"]["totals"]["fixed"]
        rows.append({**rec["point"],
                     "yield_kWh_per_kWp_loss0": tot["E_y"], "sd_interannual_kWh": tot["SD_y"],
                     "irradiation_kWh_per_m2": tot["H(i)_y"],
                     "slope_deg": fx["slope"]["value"], "azimuth_deg": fx["azimuth"]["value"],
                     "radiation_db": b["inputs"]["meteo_data"]["radiation_db"]})
    df = pd.DataFrame(rows)
    dst = PROCESSED / "pvgis_it_yield.csv"
    df.to_csv(dst, index=False)
    print(f"wrote {dst.name}: {len(df)} points ok, {len(failed)} failed")
    for p, s, msg in failed[:5]:
        print("  failed:", p, s, msg)
    return df


if __name__ == "__main__":
    existing = sorted(Path(raw_dir("pvgis")).glob("pvcalc_responses.jsonl"))
    df = process(existing[0] if "--no-fetch" in sys.argv and existing else fetch())
    print(df.yield_kWh_per_kWp_loss0.describe().round(0).to_string())
