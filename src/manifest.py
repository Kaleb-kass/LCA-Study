"""Raw-data bookkeeping: where raw files go and how they are recorded in data/raw-manifest.csv.

Raw files are immutable: data/raw/<source_id>/<retrieval date>/<file>. Every file gets one manifest
row with URL, date, SHA-256, licence and citation. Re-recording the same file replaces its row.
"""
import csv
import datetime as dt
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MANIFEST = ROOT / "data" / "raw-manifest.csv"
FIELDS = ["source_id", "file", "url", "retrieved", "sha256", "licence", "citation", "notes"]


def raw_dir(source_id: str) -> Path:
    d = RAW / source_id / dt.date.today().isoformat()
    d.mkdir(parents=True, exist_ok=True)
    return d


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def record(source_id: str, path: Path, url: str, licence: str, citation: str, notes: str = "") -> None:
    rel = Path(path).resolve().relative_to(ROOT).as_posix()
    rows = []
    if MANIFEST.exists():
        with open(MANIFEST, newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["file"] != rel]
    rows.append({
        "source_id": source_id, "file": rel, "url": url, "retrieved": dt.date.today().isoformat(),
        "sha256": sha256(Path(path)), "licence": licence, "citation": citation, "notes": notes,
    })
    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
