"""Keep Brightway's data inside this project.

Import this module BEFORE bw2data / brightway25, in every script and notebook:

    import lca_env  # noqa: F401  (sets BRIGHTWAY2_DIR to <project>/brightway-data)
    import bw2data as bd

and call `lca_env.check_isolated()` once to prove nothing leaks outside the project.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "brightway-data"
DATA.mkdir(exist_ok=True)

os.environ["BRIGHTWAY2_DIR"] = str(DATA)
os.environ.setdefault("PYTHONUTF8", "1")


def check_isolated() -> None:
    """Raise if the interpreter or the Brightway data folder is outside the project."""
    prefix = Path(sys.prefix).resolve()
    if ROOT.resolve() not in prefix.parents and prefix != ROOT.resolve():
        raise RuntimeError(f"Python is not the project venv: {prefix}")
    import bw2data as bd

    bw_dir = Path(bd.projects.dir).resolve()
    if DATA.resolve() not in bw_dir.parents and bw_dir != DATA.resolve():
        raise RuntimeError(f"Brightway data folder is outside the project: {bw_dir}")
    print(f"isolated OK | python: {prefix} | brightway data: {bw_dir}")
