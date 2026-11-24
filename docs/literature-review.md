# Literature review: how novel is this study?

*Search date 2026-11-24. Purpose: test the originality claims of the manuscript against the published
literature, and re-scope them where the literature shows they are not new.*

## 1. Method (reproducible)

- **Index:** OpenAlex (open scholarly index; covers journals, preprints, reviews). Not searched: Scopus,
  Web of Science, Google Scholar (no access). This is a limitation: relevant papers may be missing.
- **Queries:** 12 (listed with hit counts in `docs/literature-queries.csv`), 25 top-relevance results each,
  articles/preprints/reviews from 2005 on; run by `src/lit_search.py`. **248 unique papers** retained
  (`docs/literature-search.csv`: titles, years, venues, citations, DOIs and the queries that found each paper;
  the abstract text is third-party material, so it is kept only locally, not in the repository).
- **Screening:** keyword rules per claim on title + abstract (LCA term AND method term), then manual
  reading of the abstracts of the closest candidates. A second, title-targeted round checked specific
  papers (results kept locally). Metadata of the key papers: `docs/literature-key-papers.csv`.
- **Full text read:** only Kim, Mutel & Hellweg (2025), the closest competitor (open access, CC BY).
  All other judgements rest on abstracts and should be re-checked on the full texts before submission.

## 2. Findings by claim

| # | Claim in the manuscript | Verdict | Closest prior work | How to word it |
|---|---|---|---|---|
| 1 | Dependent (shared-background) sampling is needed in comparative LCA | **Not new** | Henriksson et al. 2015; Mendoza Beltrán et al. 2018 ("common uncertainties... disregarding them can lead to incorrect recommendations"); Qin & Suh 2018; Groen & Heijungs 2017; Gregory et al. 2016 | Cite as established; we apply it |
| 2 | Sensitivity analysis aimed at the *comparison*, not each system | **Partly done already** | Gregory et al. 2016 (parameters "with the most influence on this difference"); Ravikumar et al. 2018 (decision-driven sensitivity analysis of three PV technologies: uncertainty in the "critical" metal-depletion indicator would not improve the decision); Marchese et al. 2018 (value of information in LCA) | Not a methodological first. What remains ours: a variance-based (Sobol) quantification of how much of each shared parameter's importance disappears in the difference, for electricity technologies, with open data |
| 3 | Open, parameterised, Sobol-based LCA of electricity technologies | **Not new as a tool** | Jolivet et al. 2021 (`lca_algebraic`, PV); Cucurachi et al. 2021 (moment-independent GSA, PV, Activity Browser); Douziech et al. 2021 (geothermal); Kim et al. 2025 (Swiss electricity mixes) | Ours is a compact Italian gas/wind/PV case with open data only |
| 4 | First grading of SHAP / permutation importance against exact Sobol in LCA | **Overstated: must be reworded** | **Kim, Mutel & Hellweg 2025** use XGBoost + SHAP as the sensitivity metric for correlated LCA inputs (full text read). They do not validate SHAP against exact variance-based indices on a solvable model, and do not test permutation importance. Outside LCA, SHAP-vs-Sobol comparisons exist (IEEE Access 2022; Applied Sciences 2026) and the theory linking Shapley values and Sobol indices is established (Owen 2014; Iooss & Prieur 2019) | "A controlled test of how faithfully SHAP and permutation importance reproduce exact Sobol shares in an LCA model, motivated by the recent use of SHAP for LCA sensitivity analysis (Kim et al. 2025)" |
| 5 | Stress-test of ML surrogates inside/outside their training range | **No LCA study found (tentative)** | Simplified-model protocols validate accuracy within the parameter ranges (Jolivet et al. 2021; Douziech et al. 2021); ML-in-LCA reviews call for more uncertainty reporting; in the 248-paper pool only one LCA paper mentions extrapolation | Keep as a contribution, worded "to our knowledge", and read the ML-in-LCA reviews in full first |
| 6 | Italian gas/wind/PV, joint, with open data | **Application, not method** | Many national electricity LCAs; no joint open-data uncertainty comparison of these three for Italy found | Present as a case study that carries the methodological points |

## 3. What this means

1. The study's methodological novelty is **smaller than the first draft claimed**. Dependent sampling,
   comparison-focused sensitivity, parameterised Sobol analysis and SHAP-based GSA in LCA all exist.
2. What is defensible:
   - **Controlled validation of ML explanations** (SHAP, permutation importance) against exact variance-based
     indices in a solvable LCA model. Kim et al. adopt SHAP without this check. This is the strongest claim.
   - **Quantified cancellation:** the per-parameter loss of importance between each system and the
     difference, with an explicit shared-background design, for electricity technologies.
   - **Surrogate extrapolation test** in LCA (tentative).
3. **Option dropped from the earlier improvement list:** "decision-focused sensitivity / value of
   information" is not novel (Ravikumar 2018, Gregory 2016, Marchese 2018). It may still be useful as a
   *tool* but not as a headline claim.
4. **Best direction for more novelty, given this review:** test whether TreeSHAP-on-XGBoost recovers the
   *true* Shapley effects when inputs are correlated, using models where the exact answer is known
   (e.g. linear/Gaussian cases). This answers Kim et al. directly and is not covered by what we found.
   Second: formalise when a shared parameter cancels (analytic condition) and define a comparison-relevance
   index.

## 4. Limitations of this review
Single index (OpenAlex), no Scopus/WoS; abstract-level screening except one full text; keyword rules can miss
papers using other terms (e.g. "metamodel", "emulator", "regret", "probability of superiority"); papers after
the search date, and grey literature (theses, reports), are not covered. Before submission: repeat in Scopus,
read the full texts of rows 2-5, and snowball from Kim et al. 2025 and Gregory et al. 2016.

## 4b. Update: recheck before the correlated-input test (4 further OpenAlex queries)
The general theory exists outside LCA: Owen (2014) on Sobol indices and Shapley values, Iooss & Prieur (2019),
Aas & Jullum (2021) on explanations with dependent features, da Veiga (2021), and Borgonovo & Plischke (2024,
"The many Shapley values for explainable AI: a sensitivity analysis perspective"). No LCA application of Shapley
effects, and no controlled grading of SHAP against exact Shapley effects in an LCA model, was found. The claim is
therefore the LCA-specific controlled test, worded "to our knowledge". Its outcome supports the choice made by
Kim et al. (2025) of SHAP for correlated inputs, with the caveat that the summary used (variance shares, not
mean |SHAP|) matters.

## 5. Key references (verified metadata; see `docs/literature-key-papers.csv`)
- Henriksson P.J.G., Heijungs R., et al. (2015) Product carbon footprints and their uncertainties in comparative decision contexts. *PLoS ONE*. doi:10.1371/journal.pone.0121221
- Gregory J.R., Noshadravan A., Olivetti E.A., Kirchain R.E. (2016) A methodology for robust comparative life cycle assessments incorporating uncertainty. *Environ. Sci. Technol.* doi:10.1021/acs.est.5b04969
- Mendoza Beltrán A., Prado V., Font Vivanco D., Henriksson P.J.G., et al. (2018) Quantified uncertainties in comparative life cycle assessment: what can be concluded? *Environ. Sci. Technol.* doi:10.1021/acs.est.7b06365
- Ravikumar D., Seager T.P., Cucurachi S., Prado V., et al. (2018) Novel method of sensitivity analysis improves the prioritization of research in anticipatory life cycle assessment of emerging technologies. *Environ. Sci. Technol.* doi:10.1021/acs.est.7b04517
- Marchese D., Bates M., Keisler J.M., et al. (2018) Value of information analysis for life cycle assessment: uncertain emissions in the green manufacturing of electronic tablets. *J. Clean. Prod.* doi:10.1016/j.jclepro.2018.06.113
- Qin Y., Suh S. (2018) Does the use of pre-calculated uncertainty values change the conclusions of comparative life cycle assessments? *PLoS ONE*. doi:10.1371/journal.pone.0209474
- Groen E.A., Heijungs R. (2017) Ignoring correlation in uncertainty and sensitivity analysis in life cycle assessment: what is the risk? *Environ. Impact Assess. Rev.* doi:10.1016/j.eiar.2016.10.006
- Wei W., Larrey-Lassalle P., Faure T., et al. (2014) How to conduct a proper sensitivity analysis in life cycle assessment. *Environ. Sci. Technol.* doi:10.1021/es502128k
- Jolivet R., Clavreul J., Brière R., et al. (2021) lca_algebraic: a library bringing symbolic calculus to LCA for comprehensive sensitivity analysis. *Int. J. Life Cycle Assess.* doi:10.1007/s11367-021-01993-z
- Douziech M., Ravier G., Jolivet R., et al. (2021) How far can life cycle assessment be simplified? *Environ. Sci. Technol.* doi:10.1021/acs.est.0c06751
- Cucurachi S., Blanco C.F., et al. (2021) Implementation of uncertainty analysis and moment-independent global sensitivity analysis for full-scale LCA models. *J. Ind. Ecol.* doi:10.1111/jiec.13194
- **Kim A., Mutel C., Hellweg S. (2025) Global sensitivity analysis of correlated uncertainties in life cycle assessment. *J. Ind. Ecol.* doi:10.1111/jiec.70036** (closest competitor)
- Heijungs R., Mondello A., et al. (2026) Parametrization to solve the issue of correlation in uncertainty and sensitivity analysis in LCA. *Int. J. Life Cycle Assess.* doi:10.1007/s11367-026-02704-2
- Lewerenz S., Lambrecht H., Tietze I. (2024) Can an ecological scarcity method for Germany support robust decisions? *Int. J. Life Cycle Assess.* doi:10.1007/s11367-023-02266-7 (rank acceptability of energy-generation systems under *weighting* uncertainty, not technology-parameter uncertainty)
- Owen A.B. (2014) Sobol' indices and Shapley value. *SIAM/ASA J. Uncertain. Quantif.* 2:245-251 (cited by Kim et al.)
- Iooss B., Prieur C. (2019) Shapley effects for sensitivity analysis with correlated inputs. *Int. J. Uncertain. Quantif.* 9:493-514 (cited by Kim et al.)
