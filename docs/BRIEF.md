# LCA Study: project brief

*Version 2 · 2026-11-24 · written for a fresh working session that has no memory of earlier conversations.*

**Status (updated 2026-11-24, after setup):** the study folder exists on C: (`Desktop\LCA-Study`), the isolated environment is built, Brightway 2.5 is installed and a smoke test passed; the global Python was verified unchanged. No inventory data has been downloaded. Still open: ecoinvent access, systems/region, report format.
Free disk space: C: (internal SSD) about 62 GB; D: (external, exFAT) about 1.4 TB, but Windows flags D: as "dirty / full repair needed".

---

## 1. Goal

Build a new, reproducible, open-source life-cycle assessment (LCA) of electricity generation in Python (Brightway), with a machine-learning surrogate for uncertainty and sensitivity analysis, and write it up as a report/article.

- **Audience:** PhD committees and R&D recruiters. Author: M.Sc. Energy Engineering student, University of Padova.
- **Working title (placeholder):** "Life-cycle carbon footprint of electricity generation technologies: an open-source Brightway assessment with a machine-learning surrogate for uncertainty analysis".

## 2. Ground rules (non-negotiable)

- This is a **new 2026 study**. It is not, and must never be described as, the author's 2024 course LCA project (SimaPro), whose files are lost.
- **Nothing is published, pushed, deployed or shared** (no GitHub, no website, no sending results to anyone) until the author has seen it and explicitly approved.
- Work in its **own folder, outside the personal-website repository**, with its own isolated environment (section 3) and a **local-only git repository with no remote**.
- **No invented numbers.** Every figure and table must come from a script in the repo and be traceable to a result file. Assumptions and unknowns are stated explicitly.
- **Licensed data (ecoinvent) is never committed, redistributed or published**, including derived exports.

## 3. Environment isolation (strict)

**Why:** a global install of Brightway would upgrade `numpy` from 1.26.4 to 2.2.6 and could break the author's other Python projects (wind turbine tool, condenser design, image processing). They depend on the current global packages: numpy 1.26.4, scipy 1.13.1, pandas 2.2.2, matplotlib 3.9.0 and scikit-learn 1.8.0 on Python 3.12.4.

**Rules**

- Create the project's virtual environment **first**, and confirm before **every** install that `sys.prefix` points inside the project folder.
- **Never** run `pip` against the global Python. Never use `--user`. Never upgrade or uninstall global packages.
- Take a snapshot of the global packages **before** anything is installed, and again after setup. The two must be identical.
- On this PC use `pip list --format=freeze` for the global snapshot, **not** `pip freeze`: `pip freeze` crashes because the global Python has a stale editable install (`coppeliasim-robotics`). Do not touch that package.
- `ecoinvent_interface` always creates two empty folders in `%LOCALAPPDATA%\pylca\EcoinventInterface` when imported. They hold nothing. Never use its "permanent setting": pass credentials per session (`EI_USERNAME`, `EI_PASSWORD`) and set `EI_OUTPUT_PATH` to `data/raw/`.
- Keep Brightway's data inside the project (`BRIGHTWAY2_DIR`), so it never mixes with other Brightway projects or the user-profile folders.
- Pin versions in a lock file. If the environment breaks, delete and recreate it; do not patch it.
- Register Jupyter kernels from the venv, never from the global Python.

**Commands (PowerShell, run from the project root)**

```powershell
# 1) Snapshot of the GLOBAL packages, before anything is installed
& "<user-profile>\AppData\Local\Programs\Python\Python312\python.exe" -m pip list --format=freeze > docs\global-before.txt

# 2) Create and activate the project environment
python -m venv env
.\env\Scripts\Activate.ps1
#    If activation is blocked by PowerShell policy, do not change the policy:
#    call .\env\Scripts\python.exe directly instead.

# 3) Before EVERY install this must print a path inside the project folder
python -c "import sys; print(sys.prefix)"

# 4) Keep Brightway's data inside the project
$env:BRIGHTWAY2_DIR = "$PWD\brightway-data"
$env:PYTHONUTF8 = "1"

# 5) After setup: snapshot again with the GLOBAL interpreter and compare.
#    No output from Compare-Object means nothing outside the project changed.
& "<user-profile>\AppData\Local\Programs\Python\Python312\python.exe" -m pip list --format=freeze > docs\global-after.txt
Compare-Object (Get-Content docs\global-before.txt) (Get-Content docs\global-after.txt)
```

## 4. Study design (proposal; confirm before starting)

- Follow **ISO 14040/14044**: goal and scope, inventory (LCI), impact assessment (LCIA), interpretation.
- **Functional unit:** 1 kWh of electricity delivered to the grid (Italy if the data allows, otherwise Europe).
- **Systems:** natural-gas combined cycle, onshore wind, utility-scale solar PV (optional: coal, hydro, nuclear). Cradle-to-grave where the data cover it.
- **Impact:** climate change (GWP100) as the main result; optionally a wider set (EF 3.x) as secondary.
- **Analyses:** process contribution; Monte Carlo uncertainty (at least 1,000 runs, ideally 5,000–10,000); parameter sensitivity (capacity factor, lifetime, efficiency, methane leakage).
- **ML part:** train surrogate models (linear baseline, random forest, gradient boosting, Gaussian process) on the Monte Carlo samples to predict GWP from the uncertain parameters. Cross-validate (R², RMSE) and rank drivers with feature importance or Sobol-type indices. Validate the surrogate against direct LCA recalculation and state its limits.
- **Benchmark:** compare with published life-cycle medians (e.g. IPCC AR5 WGIII Annex III). Verify the exact values from the source before citing them.

## 5. Tools

- Windows 11, Python 3.12, PowerShell or Git Bash.
- Brightway 2.5 (`brightway25`: `bw2data`, `bw2calc`, `bw2io`, `bw_simapro_csv`, `ecoinvent_interface`). A dry run showed about 56 new packages.
- Plus pandas, scikit-learn, matplotlib (installed **inside the venv only**, see section 3).

## 6. Data (open question: resolve before modelling)

- **ecoinvent is licensed.** Access through the University of Padova is unconfirmed; ask the lab or library.
- If unavailable: verify which free inventory datasets can really be downloaded and used (check each licence). If needed, build parameterized foreground models from cited literature and document every assumption. Decide the scope only after this check.
- If the original SimaPro export is ever found, `bw_simapro_csv` can import it.

## 7. Folder structure (proposal)

```
LCA-Study/
  env/               virtual environment (git-ignored)
  brightway-data/    BRIGHTWAY2_DIR (git-ignored)
  data/raw/          downloads (git-ignored)
  data/processed/    small files only
  src/  notebooks/  results/  figures/
  report/            LaTeX source, bibliography
  docs/              notes, decision log, global-before.txt, global-after.txt
  requirements.lock  README.md  .gitignore
```

## 8. Storage plan

- **Phase 1:** work on the internal SSD (C:). The study needs about 2 GB, or 7–8 GB at most with ecoinvent.
- **Phase 2:** when the study is finished, move everything to the external drive (D:) and free C:.
  - D: is exFAT, probably a spinning USB disk, and Windows currently flags it "dirty, full repair needed". **Repair it first** (the author's decision; back up first).
  - Close everything, then copy the project folder (`robocopy`). The virtual environment is path-bound: **recreate it from the lock file** instead of copying it.
  - Keep `BRIGHTWAY2_DIR` relative to the project root so the Brightway project works from its new location. Re-run one analysis and compare with the saved results before deleting the copy on C:.
  - After the study is finished the database is only an archive, so exFAT/HDD is fine. To work on it again, copy it back to the SSD.
  - Never unplug during a run. Keep a second copy of `src/`, `results/` and `report/`.

## 9. GitHub (only after approval)

- **Appropriate:** code, scripts, notebooks (check outputs for licensed data), lock file, README, small result tables and figures generated by the code, report PDF and LaTeX source, LICENSE (author to choose), CITATION file.
- **Not appropriate:** ecoinvent or derived inventory data, the Brightway project folder, the virtual environment, large Monte Carlo arrays, third-party PDFs, personal data (student ID, phone).
- **Free datasets:** check the licence before redistributing; otherwise give download and import instructions only.
- Public or private, and when, is decided with the author. The website changes only after separate approval.

## 10. Report / article

- English (Italian summary optional). LaTeX to PDF, figures generated by code.
- **Structure:** abstract; introduction; goal and scope (functional unit, boundaries, assumptions); inventory and data sources; methods (LCIA, Monte Carlo, ML surrogate, validation); results (contribution, uncertainty, sensitivity, surrogate accuracy); discussion (literature comparison, limitations, data quality); conclusions; reproducibility and data-availability statement; references; appendix (parameters, hyperparameters).
- State that no ISO critical review was performed, and add an AI-assistance disclosure per university/journal policy.
- **Quality bar:** every number reproducible from the repo with one command; no claims beyond the evidence.

## 11. Working agreements

Show the plan before each major step. Report problems honestly. Ask before installing, downloading large files, deleting or publishing. Commit small steps locally.

## 12. Open decisions

1. Working location now (C: recommended).
2. ecoinvent access?
3. Systems to compare, and region.
4. Report format (LaTeX or Word) and language.
5. GitHub public/private and licence (later).
