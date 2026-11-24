# Methodology (narrowed scope)

*Version 1 · 2026-11-24.* A compact, portfolio-sized study: small, transparent parametric models and
rigorous uncertainty analysis. This replaces the broader plan in `BRIEF.md` section 4 where they differ.

## 1. Goal and scope (ISO 14040/44 structure, no critical review)
- **Question:** what is the life-cycle carbon footprint of electricity from natural-gas combined cycle
  (CCGT), onshore wind and utility-scale PV in Italy, how certain is it, and which parameters drive it?
- **Functional unit:** 1 kWh of electricity delivered to the grid (the plant gate; no transmission losses).
- **Impact:** climate change only, GWP100 (IPCC AR6), project-owned method (`src/bw_foundation.py`).
- **Data:** open data only (no ecoinvent). Every value is in `data/processed/parameters.csv` with a source.
- **Out of scope:** other impact categories, prospective scenarios, grid integration (storage, backup),
  end-of-life credits (cut-off approach), regional siting.

## 2. Models (one equation per system)
Each system is a small parametric model. The same equations are built twice: in **Brightway** (baseline
and contribution analysis) and in **vectorised NumPy** (Monte Carlo, Sobol, surrogates). Both must agree
at the baseline and on random samples (verification test).

**Gas CCGT**
`GWP = (3.6 / η) · (EF_comb + EF_up,CO2 + EF_up,CH4 · GWP_CH4,fossil)`  [kg CO2-eq/kWh]
η = net electrical efficiency; EF per MJ of fuel (LHV). Plant construction excluded (stated limitation).

**Onshore wind**
`GWP = (1 + u_wind) · Σ_m (M_m · EF_m) / (CF · 8760 · L · 1000)`
M_m = mass of material m per MW (turbine + foundation + site cables/switchgear/transformer), from one
of three public Vestas LCAs per run; u_wind = non-material burdens (manufacturing energy, transport,
installation, electronics, O&M) that open material factors do not cover. **Calibration:** with each
plant's own capacity factor and lifetime, our materials-only result is about 60% of Vestas' result
without end-of-life credit; u_wind = Vestas/ours − 1 (0.64–0.77). Leave-one-out check: calibrating on
two plants predicts the third within ±6% (`src/calibrate_wind.py`, `results/wind_calibration.csv`).

**Utility PV (crystalline silicon, ground-mounted)**
`GWP = [E_mfg · I_grid,CN + Q_heat · EF_gas + Σ_m (M_m · EF_m)]_per m² module + BOS / (η_mod · Y · (1 − loss) · Σ_{t=0}^{L−1}(1 − d)^t)`
E_mfg = electricity per m² from polysilicon to module; I_grid,CN = grid intensity where modules are
made; BOS = mounting structure and inverter per m²; Y = PVGIS yield; η_mod = kWp per m².

**Shared background factors** (EF_steel, EF_aluminium, EF_copper, EF_concrete, EF_glass, EF_composite,
EF_plastics, grid intensities, EF_gas) appear in more than one system and are sampled **once per run**
for all systems: this is what makes the comparison *joint and correlated*.

## 3. Analyses
1. **Baseline and contribution** (Brightway): which inputs dominate each system.
2. **Monte Carlo** (N = 10,000, shared samples): distributions, P(rank reversal) between systems,
   comparison with published life-cycle medians (IPCC AR5 Annex III, verified from the source).
3. **Global sensitivity (Sobol)**: first- and total-order indices per system (Saltelli sampling, Jansen
   estimators), implemented in NumPy and **validated on the Ishigami test function** (known indices).
4. **Surrogate stress-test**: train linear regression, random forest, gradient boosting and a Gaussian
   process on Monte Carlo samples; test them (a) inside the training range, (b) outside it (trained on
   the central part of the parameter space, tested on the tails), and (c) on whether their Sobol indices
   match the exact ones. Report where each surrogate fails. The model is cheap, so the "truth" is always
   available: this is the point of the test.

5. **Explainable-ML check** (`src/xai.py`): gradient-boosting and random-forest surrogates (300 and
   1,000 training runs) explained with mean |SHAP|, SHAP variance share and permutation importance;
   each graded against the exact Sobol total-order shares (rank correlation, top-3 match, max share
   error, and the rank of the shared steel factor in the PV − wind comparison).

## 4. Originality (to be confirmed by a short literature check before claiming it)
1. A *joint, correlated* uncertainty comparison of the three technologies for Italy (shared background
   samples, probability of rank reversal), instead of separate per-technology studies.
2. A *stress-test of ML surrogates* against an exactly computable LCA model, including extrapolation and
   sensitivity-index fidelity, which surrogate studies rarely report.
3. Grading ML explanations (SHAP, permutation importance) against exact variance-based sensitivity
   in an LCA model, including whether they detect uncertainty cancellation in a comparison.
4. Fully open and reproducible (every number traceable to a script and an open source).

**Utility PV, as built:** the silicon chain follows the IEA PVPS 2020 Chinese unit processes
(MG-Si → solar-grade Si → CZ ingot → wafer → cell → panel), with electricity at the Chinese grid
intensity (Ember, life cycle), process heat as natural gas, and the fossil CO2 of MG-Si reduction.
Lifetime output per m²: `P · H_i · PR · (L − d·L²/2)` (linear degradation, integrated over the life),
with H_i = PVGIS in-plane irradiation at a randomly drawn Italian site. Cut-offs: process chemicals,
metallisation pastes, argon, transport, zinc coating and transformer oil.

## 5. Distributions
Each parameter gets a distribution from its sources: a single value with a stated spread → triangular;
two to four values → uniform over the range; data series (PVGIS grid, Eurostat years, Ember years) →
empirical resampling. IEA PVPS inventory values carry their own pedigree uncertainty (SD95), used as
lognormal. **Assumption A1:** a background factor known from one source only gets a triangular ±20%
spread. Every choice is recorded in `parameters.csv` (column `processing_note`).

## 5b. Verification and validation
- **Verification:** Brightway and NumPy implementations agree to machine precision at the baseline and
  on random parameter sets (`src/bw_models.py`).
- **Sobol estimator:** validated against the analytic indices of the Ishigami function (`src/sobol.py`).
- **Wind:** calibrated on, and cross-validated against, three ISO-reviewed manufacturer LCAs.
- **Benchmark:** all three medians fall inside the IPCC AR5 ranges (Annex III, Table A.III.2):
  `results/benchmark_ipcc.csv`.

## 6. Deliverables
`results/` (tables), `figures/` (generated by code), and a short report (LaTeX/PDF) with a
reproducibility statement and the limitations of the open-data approach.
