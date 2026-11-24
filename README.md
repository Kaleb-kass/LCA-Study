# Open-data LCA of gas, wind and solar electricity in Italy

Life-cycle carbon footprint of 1 kWh delivered to the Italian grid by a natural-gas combined-cycle plant,
onshore wind and utility-scale PV, built with **open data only** (no ecoinvent) in Python and Brightway, with a
joint uncertainty analysis, global sensitivity analysis (Sobol, Shapley), and a test of machine-learning
surrogates and their explanations (SHAP, permutation importance) against exact answers.

> **Status: preprint, not yet peer reviewed.** No ISO critical review was performed. The manuscript is
> [`report/main.pdf`](report/main.pdf); the plan and decisions are in [`docs/`](docs/).

## Headline results (g CO2-eq per kWh, median and 95 % interval, 10,000 joint Monte Carlo runs)

| System | Result | IPCC AR5 median (range) |
|---|---|---|
| Natural-gas CCGT | 473 (435-516) | 490 (410-650) |
| Utility-scale PV | 25 (18-38) | 48 (18-180) |
| Onshore wind | 15 (10-21) | 11 (7-56) |

- Wind is below PV in 99.5 % of runs, but this depends on a dated PV mounting-structure inventory (82 % if the
  structure is four times lighter).
- A shared uncertainty can dominate each system yet cancel in the comparison: the steel emission factor has a
  total-order Sobol index of 0.41 for wind and 0.19 for PV, but 0.03 for their difference. A first-order
  *sharing factor* R = (a-b)^2/(a^2+b^2) predicts this (R = 0.001 for steel).
- ML explanations find the right top drivers but misstate their variance shares by up to 0.16. With correlated
  inputs, SHAP variance shares stay closest to exact Shapley effects; Sobol indices that ignore the dependence and
  permutation importance degrade.

Positioning against the literature (several of these ideas already exist; see what is and is not new):
[`docs/literature-review.md`](docs/literature-review.md).

## What is in the repository

```
src/             code: models, sampling, Sobol/Shapley estimators, surrogates, figures, report numbers
src/data/        fetch + process scripts for Eurostat, Ember, PVGIS
data/processed/  parameter table (46 parameters with distributions and sources) and small processed tables
data/raw-manifest.csv   every raw download: URL, date, SHA-256, licence, citation (the raw files are not included)
results/         result tables written by the scripts
figures/         figures (PNG + PDF) and the interactive explorer (figures/explorer.html)
report/          manuscript source (LaTeX), bibliography, generated numbers, build script, PDF
docs/            methodology, data sources and licences, decision log, literature review
```

Every number in the manuscript is a macro generated from `results/` by `src/report_numbers.py`.

## Reproduce

Windows 11 and PowerShell, Python 3.12. The scripts keep all Brightway data inside the project.

```powershell
python -m venv env
.\env\Scripts\python.exe -m pip install -r requirements.lock
.\env\Scripts\python.exe -c "import sys; print(sys.prefix)"   # must print a path inside this folder
.\env\Scripts\python.exe src\smoke_test.py                    # expected: SMOKE TEST PASSED
```

Run the steps in this order (raw data are downloaded by the scripts into `data/raw/`, which is git-ignored):

```powershell
.\env\Scripts\python.exe src\bw_foundation.py     # Brightway project, biosphere, GWP100 (IPCC AR6) method
.\env\Scripts\python.exe src\data\eurostat.py     # Italian wind/PV capacity factors, gas-plant efficiency
.\env\Scripts\python.exe src\data\ember.py        # grid CO2 intensity (PV manufacturing countries)
.\env\Scripts\python.exe src\data\pvgis.py        # PV yield grid over Italy (about 10-15 min)
.\env\Scripts\python.exe src\calibrate_wind.py    # wind non-material uplift from Vestas LCAs
.\env\Scripts\python.exe src\bw_models.py         # Brightway baseline and contributions, verified against NumPy
.\env\Scripts\python.exe src\analysis.py          # joint Monte Carlo, Sobol indices
.\env\Scripts\python.exe src\surrogates.py        # surrogate stress-test (slow: over an hour)
.\env\Scripts\python.exe src\surrogates_pce.py    # polynomial-chaos surrogate added to the stress-test
.\env\Scripts\python.exe src\xai.py               # SHAP / permutation importance vs exact Sobol
.\env\Scripts\python.exe src\cancellation.py      # sharing factor, joint vs independent sampling
.\env\Scripts\python.exe src\tail.py              # tail sensitivity
.\env\Scripts\python.exe src\robustness.py        # robustness to the assumed spreads
.\env\Scripts\python.exe src\shapley_test.py      # explanations under correlated inputs vs exact Shapley effects (about 15 min)
.\env\Scripts\python.exe src\figures.py           # figures
.\env\Scripts\python.exe src\export_explorer.py   # data for the interactive explorer
```

Some PDF source tables were transcribed by hand into `data/processed/transcriptions/` (page and table numbers
are in the parameter table); the PDFs themselves are not redistributed. `src\lit_search.py` repeats the
literature search (OpenAlex); abstracts are stored locally only.

**Interactive explorer:** open `figures/explorer.html` in a browser (it bundles Plotly and works offline). It has
a clickable map of the 527 PVGIS sites, live what-if sliders that re-run the model in the browser, and the
uncertainty and sensitivity views. GitHub shows the HTML as source; download the repository to use it.

**Report (LaTeX to PDF):** the compiler is the portable [Tectonic](https://tectonic-typesetting.github.io/)
0.17.0, placed in `tools/` (git-ignored; download it from its release page if missing).

```powershell
powershell -ExecutionPolicy Bypass -File report\build.ps1     # writes report\main.pdf
```

## Data and licences

Sources, access method, licence and processing of every input are in
[`docs/data-sources.md`](docs/data-sources.md) and `data/raw-manifest.csv`. In short: IEA PVPS 2020 inventories
and guidelines, PVGIS (EU JRC), Eurostat (CC BY 4.0), Ember (CC BY 4.0), ISPRA, IEA LNG report (CC BY 4.0),
worldsteel, International Aluminium Institute, International Copper Association, public Vestas LCAs, IPCC AR5
and AR6 values. One candidate source, the IEA PVPS 2026 inventories, was **not used** because its licence
(CC BY-NC-SA 4.0) prohibits text and data mining. No licensed database (ecoinvent) was used.

**Attributions and disclaimer.** This work contains data from Eurostat, Ember and the IEA (all CC BY 4.0) and from
PVGIS of the European Commission's Joint Research Centre. Capacity factors, efficiencies, yields and all other
quantities derived from these sources were calculated or modified by the author; the original providers are not
responsible for the derived values or for their use. Values from the other reports are cited where used; the
International Aluminium Institute owns its datasets and may revise them.

## Limitations (see the manuscript for the full list)

PV inventories describe 2018-2020 technology and the only open ground-mount inventory is a heavy, dated
structure; several background factors are single values from industry associations or secondary listings, with an
assumed +-20 % spread; the wind uplift is calibrated on one manufacturer's LCAs; the correlated pairs in the
Shapley test are assumed; the literature search used one index (OpenAlex).

## Licence

- **Code** (`src/`, `report/build.ps1`, scripts): MIT, see [`LICENSE`](LICENSE).
- **Text, figures, results and the original tables** (manuscript, `docs/`, `figures/`, `results/`, parameter
  table): CC BY 4.0, see [`LICENSE-CC-BY-4.0.txt`](LICENSE-CC-BY-4.0.txt).
- **Third-party data and material** keep their own licences and terms (listed in `data/raw-manifest.csv`); the
  CC BY applies only to our own contribution. `figures/plotly.min.js` is Plotly.js (MIT, see its header).

## Citation

See [`CITATION.cff`](CITATION.cff). The manuscript is a preprint and has not been peer reviewed.
