# LCA Study

Open-source life-cycle assessment (LCA) of electricity generation with Brightway, plus a machine-learning
surrogate for uncertainty and sensitivity analysis. **Local-only project: nothing is published, pushed or
shared without the author's explicit approval.** Full plan: [`docs/BRIEF.md`](docs/BRIEF.md).

> This is a new 2026 study. It is not the author's 2024 course LCA project.

## Status
- Folder, isolated environment and Brightway verified (`src/smoke_test.py` passes).
- No inventory data downloaded yet. Open decisions are listed in `docs/BRIEF.md`, section 12.

## Run anything in the project environment
From this folder (PowerShell), call the environment's Python directly:

```powershell
.\env\Scripts\python.exe -c "import sys; print(sys.prefix)"   # must print a path inside this folder
.\env\Scripts\python.exe src\smoke_test.py                    # expected: SMOKE TEST PASSED
```

Every script imports `lca_env` **before** `bw2data`, so Brightway keeps all its data in `brightway-data/`.
Never run `pip` with the global Python. Rebuild the environment from the lock file if needed:

```powershell
python -m venv env
.\env\Scripts\python.exe -m pip install -r requirements.lock
```

## Layout
```
src/            code (lca_env.py keeps Brightway inside the project; smoke_test.py checks the setup)
docs/           BRIEF.md (plan and rules), decision-log.md, global-*.txt (local snapshots, git-ignored)
env/            virtual environment            (git-ignored)
brightway-data/ Brightway projects and databases (git-ignored)
requirements.lock  pinned package versions
```
More folders (`data/`, `results/`, `figures/`, `report/`, `notebooks/`) are created when they get content.

## Rules in short
Separate environment; no invented numbers; licensed data (ecoinvent) is never committed or published;
ask before publishing anything.
