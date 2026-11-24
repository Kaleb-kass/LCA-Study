# Literature notes: positioning the originality claims

*2026-11-24. Non-exhaustive search (web search snippets). Read the full texts before citing.*

## 1. Correlated (dependent) sampling in comparative LCA — NOT new as a method
- Qin & Suh (2018), PLOS ONE: dependent vs independent Monte Carlo in comparative LCA; for
  electricity processes, independent sampling moderated conclusions in 10.5% of pairs, never reversed them.
- Groen & Heijungs (2017), Environmental Impact Assessment Review, "Ignoring correlation in uncertainty
  and sensitivity analysis in LCA: what is the risk?" (artificial electricity case).
- Heijungs et al. (2019), Int J LCA, commentary on correlated uncertainties in comparative LCA.
- Kim, Mutel & Hellweg (2025), J Industrial Ecology 29(4):1090-1104: GSA with correlated inputs,
  open-source code.
- Lewerenz et al. (2024), Int J LCA: rank acceptability of energy systems under Monte Carlo.

**Our claim, reworded:** an application of dependent sampling to Italian gas, wind and PV with fully
open data, plus a Sobol decomposition of the *difference* between technologies, which makes the
cancellation of shared uncertainties (steel factor) explicit and quantified.

## 2. SHAP / ML importance vs Sobol — compared in other fields, not found in LCA
- Hydrology (HESS technical note, 2026), structural engineering (MDPI Applied Sciences, 2026),
  aerodynamic design (HAL preprint), materials (arXiv preprint): SHAP and Sobol answer different
  questions; agreement depends on sampling design.

**Our claim:** to our knowledge, the first grading of SHAP and permutation importance against exact
Sobol indices in an LCA model, including detection of uncertainty cancellation in a comparison.

## 3. Surrogate extrapolation — known weakness elsewhere, rarely tested in LCA
- Process-design and EV-battery studies report tree ensembles degrading out of domain; reviews of ML in
  LCA (Leiden) call for model-uncertainty reporting.

**Our claim:** a systematic in- vs out-of-range test of four surrogates against an exactly computable
LCA model, with sensitivity-index fidelity.
