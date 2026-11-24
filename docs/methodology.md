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

6. **Sharing factor** (`src/cancellation.py`): for two systems sharing parameter i with local sensitivities a_i, b_i,
   R_i = (a_i - b_i)^2 / (a_i^2 + b_i^2) is the ratio of the variance it adds under shared vs independent draws.
   R = 0 means perfect cancellation, 1 no effect of sharing, up to 2 amplification. The linearised variance shares of
   PV - wind are checked against the exact first-order Sobol indices; the Monte Carlo is also run with independent
   draws for the two systems.
7. **Tail sensitivity** (`src/tail.py`): Sobol total-order indices of threshold-excess outputs (upper 10 % of PV and
   wind; the 10 % of runs where PV is closest to wind), same parameter set as the whole-distribution analysis.
8. **Robustness** (`src/robustness.py`): single-source spreads (assumption A1) narrowed, widened or made uniform;
   all parametric spreads halved and doubled (lower bounds floored at 10 % of the central value).
9. **Polynomial-chaos surrogate** (`src/pce.py`, `src/surrogates_pce.py`): sparse degree-2 Legendre expansion fitted by
   Lasso, added to the surrogate stress-test; its Sobol indices follow analytically from the coefficients.

10. **Explanations under correlated inputs** (`src/dependence.py`, `src/shapley_test.py`): the PV - wind model is reduced to
    8 parameters and three assumed correlated pairs are imposed through a Gaussian copula (rho = 0, 0.3, 0.6, 0.9). The exact
    answer is the Shapley effects (Owen 2014), estimated by nested Monte Carlo with exact conditional draws; the estimator is
    validated on a linear-Gaussian model with an analytic answer and, at rho = 0, against the first- and total-order Sobol
    indices. Graded against it: TreeSHAP (interventional and path-dependent, the default of `shap.TreeExplainer`,
    summarised as mean|phi| and covariance shares), permutation importance, Sobol ignoring the dependence, and an analytic
    linear rule. Caveat: Shapley effects are one definition of the 'right' answer; interventional SHAP answers a related but
    different (marginal) question, so a gap is reported as 'which question each method answers', not only as an error.

## 4. Originality (checked in `docs/literature-review.md`; claims re-scoped there)
Dependent sampling, comparison-focused sensitivity and SHAP-based sensitivity analysis in LCA already exist
(see the review). What the study contributes:
1. A joint-sampling, open-data case study of gas, wind and PV in Italy, with a Sobol decomposition of the
   *difference* and a first-order sharing factor that predicts which shared parameters cancel.
2. A controlled test of how faithfully SHAP and permutation importance reproduce exact Sobol shares in an LCA
   model (Kim et al. 2025 use SHAP in LCA without this check).
3. A stress-test of ML surrogates inside and outside their training range (no LCA study found; tentative).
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
