"""Load data/processed/parameters.csv and turn it into central values or random samples.

Distributions (columns p1, p2, p3):
  fixed       p1
  uniform     p1 = low, p2 = high
  triangular  p1 = min, p2 = mode, p3 = max
  lognormal   p1 = median, p2 = SD95 (squared geometric SD, ecoinvent/pedigree convention):
              ln X ~ N(ln p1, (ln p2 / 2)^2), so 95% of values lie in [p1/p2, p1*p2]
  empirical   values read from a processed CSV ('data' column); one value drawn per run
  choice      index of one row of a CSV (e.g. which Vestas plant); one row drawn per run

Central values: fixed value, uniform midpoint, triangular mode, lognormal median, empirical median,
choice -> all rows averaged (handled in the model).
Every parameter is sampled ONCE per run and shared by all systems that use it (joint, correlated
comparison).
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
PARAMS_CSV = PROCESSED / "parameters.csv"


_TABLE_OVERRIDE = None


def use_table(table) -> None:
    """Temporarily replace the parameter table in memory (robustness checks); use_table(None) restores the file."""
    global _TABLE_OVERRIDE
    _TABLE_OVERRIDE = table


def load_table() -> pd.DataFrame:
    return _TABLE_OVERRIDE.copy() if _TABLE_OVERRIDE is not None else pd.read_csv(PARAMS_CSV)


def _read_data(spec: str) -> np.ndarray:
    """spec = 'file.csv:column[:filters]', filters like 'area=China;year>=2015;scale=0.001'."""
    parts = spec.split(":")
    df = pd.read_csv(PROCESSED / parts[0], comment="#")
    col, scale = parts[1], 1.0
    if len(parts) > 2:
        for f in parts[2].split(";"):
            if f.startswith("scale="):
                scale = float(f.split("=")[1])
            elif ">=" in f:
                k, v = f.split(">="); df = df[df[k] >= float(v)]
            elif "<=" in f:
                k, v = f.split("<="); df = df[df[k] <= float(v)]
            elif "=" in f:
                k, v = f.split("="); df = df[df[k].astype(str) == v]
    vals = df[col].to_numpy()
    if vals.dtype.kind in "fi":
        vals = vals.astype(float) * scale
        vals = vals[~np.isnan(vals)]
    if len(vals) == 0:
        raise ValueError(f"no data for {spec}")
    return vals


def central_value(r):
    d = r.distribution
    if d == "fixed":
        return float(r.p1)
    if d == "uniform":
        return (r.p1 + r.p2) / 2
    if d == "triangular":
        return float(r.p2)
    if d == "lognormal":
        return float(r.p1)
    if d == "empirical":
        return float(np.median(_read_data(r.data)))
    if d == "choice":
        return None  # model averages over all rows
    raise ValueError(f"unknown distribution {d} for {r.name}")


def central(skip: tuple = ()) -> dict:
    return {r.name: central_value(r) for r in load_table().itertuples() if r.name not in skip}


def uncertain_names() -> list[str]:
    t = load_table()
    return t.loc[t.distribution != "fixed", "name"].tolist()


def sample(n: int, rng: np.random.Generator) -> dict:
    """Independent draws for every parameter (fixed ones broadcast)."""
    out = {}
    for r in load_table().itertuples():
        d = r.distribution
        if d == "fixed":
            out[r.name] = np.full(n, float(r.p1))
        elif d == "uniform":
            out[r.name] = rng.uniform(r.p1, r.p2, n)
        elif d == "triangular":
            out[r.name] = rng.triangular(r.p1, r.p2, r.p3, n)
        elif d == "lognormal":
            out[r.name] = np.exp(rng.normal(np.log(r.p1), np.log(r.p2) / 2, n))
        elif d == "empirical":
            out[r.name] = rng.choice(_read_data(r.data), n)
        elif d == "choice":
            out[r.name] = rng.integers(0, len(_read_data(r.data)), n)
    return out


def from_unit(u: np.ndarray, names: list[str]) -> dict:
    """Map uniform [0,1) samples (columns = names) to parameter values by inverse CDF.
    Used by the Sobol analysis (Saltelli matrices). Fixed parameters are added at their value."""
    from scipy import stats

    t = load_table().set_index("name")
    out = {}
    for j, name in enumerate(names):
        r, x = t.loc[name], u[:, j]
        d = r.distribution
        if d == "uniform":
            out[name] = r.p1 + x * (r.p2 - r.p1)
        elif d == "triangular":
            c = (r.p2 - r.p1) / (r.p3 - r.p1) if r.p3 > r.p1 else 0.5
            out[name] = stats.triang.ppf(x, c, loc=r.p1, scale=r.p3 - r.p1)
        elif d == "lognormal":
            out[name] = np.exp(stats.norm.ppf(x, np.log(r.p1), np.log(r.p2) / 2))
        elif d == "empirical":
            vals = _read_data(r.data)
            out[name] = vals[np.minimum((x * len(vals)).astype(int), len(vals) - 1)]
        elif d == "choice":
            k = len(_read_data(r.data))
            out[name] = np.minimum((x * k).astype(int), k - 1)
    for r in t[t.distribution == "fixed"].itertuples():
        out[r.Index] = np.full(len(u), float(r.p1))
    return out
