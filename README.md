# LCA Study

Open-source life-cycle assessment (LCA) of electricity generation with Brightway, plus a machine-learning
surrogate for uncertainty and sensitivity analysis. **Local-only project: nothing is published, pushed or
shared without the author's explicit approval.** Full plan: [`docs/BRIEF.md`](docs/BRIEF.md).

> This is a new 2026 study. It is not the author's 2024 course LCA project.

## Status
- Folder, isolated environment and Brightway verified (`src/smoke_test.py` passes).
- Open-data route (no ecoinvent); gas, wind and PV in Italy. Data pipeline and GWP100 method built;
  system models not yet built. Decisions: `docs/decision-log.md`.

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

## Rebuild the data and the Brightway foundation
Each script fetches its raw data into `data/raw/` (git-ignored, recorded in `data/raw-manifest.csv`)
and writes tidy tables to `data/processed/`. Add `--no-fetch` to reprocess an existing download
(Ember, PVGIS).

```powershell
.\env\Scripts\python.exe src\bw_foundation.py   # Brightway project, biosphere, GWP100 (IPCC AR6) method
.\env\Scripts\python.exe src\data\eurostat.py   # Italian wind/PV capacity factors
.\env\Scripts\python.exe src\data\ember.py      # grid CO2 intensity (PV manufacturing countries)
.\env\Scripts\python.exe src\data\pvgis.py      # PV yield grid over Italy (~10-15 min)
```
Sources, licences and processing rules: [`docs/data-sources.md`](docs/data-sources.md).

## Run the study and make the figures
```powershell
.\env\Scripts\python.exe src\calibrate_wind.py     # wind non-material uplift from Vestas LCAs
.\env\Scripts\python.exe src\bw_models.py          # Brightway baseline + contribution, verified vs NumPy
.\env\Scripts\python.exe src\analysis.py           # Monte Carlo, Sobol indices
\env\Scripts\python.exe src\cancellation.py       # sharing factor, joint vs independent sampling
\env\Scripts\python.exe src\tail.py               # tail sensitivity (threshold-excess Sobol)
\env\Scripts\python.exe src\robustness.py         # robustness to the assumed spreads
\env\Scripts\python.exe src\surrogates_pce.py     # polynomial-chaos surrogate added to the stress-test
\env\Scripts\python.exe src\xai.py                # SHAP / permutation importance vs exact Sobol
\env\Scripts\python.exe src\shapley_test.py       # explanations under correlated inputs vs exact Shapley effects (~15 min)
\env\Scripts\python.exe src\lit_search.py         # reproducible literature search (OpenAlex)
.\env\Scripts\python.exe src\surrogates.py         # ML surrogate stress-test (slow)
.\env\Scripts\python.exe src\figures.py            # figures/fig0-fig4 (PNG 300 dpi + PDF)
.\env\Scripts\python.exe src\export_explorer.py    # data for the interactive explorer
```
**Interactive explorer:** open `figures/explorer.html` in a browser (needs internet once, for the
Plotly library). It has a clickable map of Italy, live what-if sliders that re-run the model in the
browser, uncertainty and sensitivity charts, light/dark mode. It is a local file: nothing is published.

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

## Build the report (LaTeX -> PDF)
The report source is `report/main.tex`; every number in it is generated from `results/` by
`src/report_numbers.py`. Compiler: portable Tectonic in `tools/` (not committed; re-download from the
official GitHub release, version 0.17.0, if missing).
```powershell
powershell -ExecutionPolicy Bypass -File report\build.ps1      # writes report\main.pdf
```
