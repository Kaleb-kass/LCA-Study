# Data sources, acquisition and processing

*Version 1 · 2026-11-24 · data-feasibility check for the open-data route (no ecoinvent).*

This file lists every input the models need. For each input it gives the open source, how we get the data,
the licence status, and the processing that turns raw data into a model parameter.
**No numerical values appear here on purpose.** Values enter the project only through scripts that read
the primary source, and they are recorded in `data/processed/parameters.csv` with a source ID.

Status legend:
- **OK**: source found, access clear, reuse allowed with attribution (still confirm on the source page before use).
- **CHECK**: source found, but the licence, format or exact table still needs confirming.
- **GAP**: no adequate open source found yet. A literature search is needed.

All statuses come from a first-pass web search on 2026-11-24. Before a source is used, its licence is
confirmed on the original page and recorded in the manifest (section 1).

---

## 1. How data enter the project (applies to every source)

1. **Fetch by script, never by hand.** Each source has a script in `src/data/fetch_<source>.py`. Where a
   source offers no API (PDF reports), the script downloads the PDF and a second script, or a documented
   manual transcription in `data/processed/transcriptions/<source>.csv`, extracts the table, with page and
   table numbers recorded.
2. **Raw files are immutable.** Downloads go to `data/raw/<source>/<retrieval-date>/` (git-ignored) and are
   never edited.
3. **Manifest.** Every download adds a row to `data/raw-manifest.csv` (committed): source ID, URL, retrieval
   date, SHA-256 checksum, licence as stated on the page, and the citation.
4. **Processing scripts** (`src/data/process_<source>.py`) write tidy tables to `data/processed/`. Every
   transformation is in code, so it can be re-run with one command.
5. **Parameter table.** Processed values end up in `data/processed/parameters.csv` with these columns:
   `name, system, unit, distribution, p1, p2, p3, source_id, processing_note`. The Brightway models read only
   this table.

## 2. Processing steps used throughout

| Step | What we do | Why |
|---|---|---|
| Unit harmonisation | Convert every quantity to SI-based units: kg, MJ, kWh, kg CO2-eq. Conversions are in one module (`src/units.py`) | Sources mix tonnes per MW, % by mass, GJ, Nm³ and similar units |
| Functional-unit scaling | Divide life-cycle burdens by lifetime electricity delivered to the grid (see the per-system formulas below) | Functional unit = 1 kWh delivered to the grid |
| From ranges to distributions | 1 source → triangular around the reported value with a documented spread. 2–4 sources → uniform or triangular over the reported values. ≥5 sources → fit a lognormal and test the fit. Each choice is logged | We need distributions for Monte Carlo, and literature mostly gives point values or ranges |
| Annual vs lifetime variability | Capacity factors are lifetime averages. We use the spread **across plants and regions**, or of multi-year means, **not** the spread of single years | The spread of single years would overstate the uncertainty in a 20–30-year average |
| Capacity weighting | National averages built from regional data are weighted by installed capacity (mid-year capacity = mean of the start-of-year and end-of-year values) | Capacity changes during the year, so year-end capacity alone biases the capacity factor low |
| Mapping materials to background | Each material from the foreground inventories is mapped to one open cradle-to-gate emission factor. The mapping table (`data/processed/material_map.csv`) is committed and reviewed | This replaces ecoinvent's background database |
| Shared background sampling | Factors that appear in more than one system (steel, concrete, aluminium, copper, grid electricity of the manufacturing country) are sampled **once per Monte Carlo run** and used by all three systems | This is the core of the joint correlated comparison (originality angle 1) |
| Recycling and end of life | Cut-off approach: burdens of recycled material enter at the use stage; recycling credits are not counted in the base case. A credit-based variant is a sensitivity case | Keeps us consistent with the IEA PVPS methodology guidelines (to confirm) |
| Characterisation | GWP100 from IPCC AR6 (fossil CH4 for fugitive natural gas) | Main impact category in the brief |

## 3. Per-system data

### 3.1 Utility-scale PV (crystalline silicon, ground-mounted, Italy)

Formula: `GWP/kWh = (manufacturing + BOS + transport + installation + EoL) / Σ_t [Y · P · (1−d)^t]`,
where Y = specific yield (kWh/kWp/yr), P = power (kWp), d = annual degradation, and t runs over the
lifetime L.

| Input | Source | How we get it | Processing | Status |
|---|---|---|---|---|
| Module, inverter, mounting and BOS material and energy inventories (per m² or kWp) | [IEA PVPS Task 12 LCI report 2026 (T12-33:2026)](https://iea-pvps.org/key-topics/t12-lci-pv-systems-2026/); predecessor: [2020 report](https://iea-pvps.org/wp-content/uploads/2020/12/IEA-PVPS-LCI-report-2020.pdf) | Download the report PDF and the datasets (ZHAW repository, DOI 10.21256/zhaw-2586) | Take **foreground quantities only** (kg material, kWh electricity, m² per kWp). Replace their ecoinvent background links with our open factors through the material map. Turn the spread across technologies (PERC, TOPCon) and the 83 factory LCAs into a distribution where the report allows | **CHECK**: LCI tables are distributed as Excel ([`IEA-PVPS-T12-33-2026-LCI-PV-SupplyChains.xlsx`](https://iea-pvps.org/wp-content/uploads/2026/07/IEA-PVPS-T12-33-2026-LCI-PV-SupplyChains.xlsx)); report DOI 10.69766/WJTE1771. Licence not stated on the landing page (footer only "© 2026 IEA PVPS"); the ZHAW record was unreachable. Whether the tables link to ecoinvent is not yet confirmed: the report PDF is downloaded but needs text extraction |
| Manufacturing-country grid intensity (mainly China, for polysilicon, wafer and cell) | [Ember yearly electricity data](https://ember-climate.org/data-catalogue/yearly-electricity-data) | Download the CSV | Take generation-weighted CO2 intensity for recent years; the multi-year spread becomes the distribution. Note: Ember gives direct combustion emissions only, not life cycle → add the upstream share as a separate, documented parameter | **OK**: CC BY 4.0, stated on [Ember's Creative Commons page](https://ember-energy.org/creative-commons/) and the site footer. CSV download available. The unit is gCO2e/kWh per country and source. Still to confirm in the methodology PDF: direct emissions only, or life cycle |
| Specific yield Y in Italy | [PVGIS 5.3 API (EU JRC)](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/getting-started-pvgis/api-non-interactive-service_en) | Script calls `re.jrc.ec.europa.eu/api/v5_3/PVcalc` for a grid of Italian sites (rate limit: 30 calls/s; we stay far below it) | Optimal-tilt, ground-mounted settings; sites weighted by regional installed PV capacity → national yield distribution | **OK**: JRC reuse with acknowledgment ([JRC licence](https://data.jrc.ec.europa.eu/licence/com_reuse)) |
| System losses, degradation d, lifetime L | IEA PVPS Methodology Guidelines (2020, 4th ed.) plus peer-reviewed degradation studies | PDF and literature | Range across sources → distribution | **CHECK**: exact recommended values to be read from the guidelines |
| Regional PV capacity (for weighting) | Terna statistics (reproduced by e.g. [Regione VdA yearbook, table 12.12](https://www.regione.vda.it/statistica/pubblicazioni/annuari/annuario2025/SITE/12/12.PDF)) | Terna download centre or yearbooks | Regional shares of installed capacity | **CHECK**: Terna terms of use not found (download centre returns 403; a 2011 informal reply allowed reuse with attribution, but an older legal notice forbade it). Fallbacks: GSE solar statistics (licence to check), or an unweighted site grid as a sensitivity case |

### 3.2 Onshore wind (Italy)

Formula: `GWP/kWh = (materials + manufacturing + transport + installation + O&M + EoL) / (P · CF · 8760 · L)`

| Input | Source | How we get it | Processing | Status |
|---|---|---|---|---|
| Turbine material composition and total mass | Public Vestas ISO LCA reports, e.g. [V163-4.5 MW (2025)](https://vestas.com/content/dam/vestas-com/global/en/sustainability/environment/Life%20Cycle%20Assessment%20of%20electricity%20production%20from%20an%20onshore%20V163-4.5MW%20wind%20plant.pdf.coredownload.inline.pdf), [V150-6.0](https://www.vestas.com:443/content/dam/vestas-com/global/en/sustainability/reports-and-ratings/lcas/LCA%20of%20Electricity%20Production%20from%20an%20onshore%20EnVentus%20V150-6.0.pdf.coredownload.inline.pdf), [V162-6.2](https://www.vestas.com:443/content/dam/vestas-com/global/en/sustainability/reports-and-ratings/lcas/LCA%20of%20Electricity%20Production%20from%20an%20onshore%20EnVentus%20V162-6.2.pdf.coredownload.inline.pdf), [V117-4.2](https://www.vestas.com:443/content/dam/vestas-com/global/en/sustainability/reports-and-ratings/lcas/LCA%20of%20Electricity%20Production%20from%20an%20onshore%20V11742MW%20Wind%20PlantFinal.pdf.coredownload.inline.pdf), [Material Use Brochure 2024](https://www.vestas.com:443/content/dam/vestas-com/global/en/sustainability/environment/2024_04_Material-Use-Brochure_Vestas.pdf.coredownload.inline.pdf); other manufacturers' EPDs to reduce the dependence on one manufacturer | Download the PDFs; transcribe the material tables (page and table recorded) | Convert % by mass × total mass → kg per material, then divide by rated power → **kg/MW**. Turbine, foundation and grid connection kept separate. The spread across turbine models → distribution. The reports' own CO2 results are used **only as a validation benchmark**, never as inputs | **OK** for factual extraction with citation; the PDFs themselves are not redistributed |
| Capacity factor CF in Italy | Terna regional generation and capacity statistics; fallback: Eurostat national energy statistics | Download centre / Eurostat API | CF = generation / (mid-year capacity × 8760). Use the spread across regions and multi-year means (section 2), not single years | **OK via Eurostat**: [Eurostat copyright notice](https://ec.europa.eu/eurostat/en/help/copyright-notice): CC BY 4.0; changes to the data must be stated, with a disclaimer of Eurostat responsibility. National data are enough because the regional angle was not chosen. Dataset codes (installed capacity, production by technology) still to confirm. Terna is optional |
| Lifetime L, O&M (gearbox and blade replacements), transport distances | Vestas reports (stated assumptions) plus literature | As above | Range → distribution | **CHECK** |

### 3.3 Natural-gas combined cycle (Italy)

Formula: `GWP/kWh = 3.6 MJ/kWh / η · (EF_combustion + EF_upstream) + infrastructure`, with
`EF_upstream = Σ_origins share_o · (production and processing + transport_o + CH4 leakage_o · GWP_CH4)`

| Input | Source | How we get it | Processing | Status |
|---|---|---|---|---|
| Net efficiency η of the Italian CCGT fleet | ISPRA, [CO2 emissions in the electricity sector (Rapporti 413/2025)](https://emissioni.sina.isprambiente.it/wp-content/uploads/2025/05/Le-emissioni-di-CO2-nel-settore-elettrico_r413-2025_def.pdf) and the [2026 edition](https://www.isprambiente.gov.it/en/publications/reports/power-sector-co-2-emissions-and-other-impacts-edition-2026) | Download the PDF | Fleet average from fuel input ÷ net generation; the range from part-load operation and plant age comes from literature | **Licence OK**: [ISPRA legal notes](https://www.isprambiente.gov.it/it/copyright): CC BY 4.0 unless otherwise stated, cite the source and the URL. The efficiency table is not yet located: the PDF is downloaded but needs text extraction |
| Combustion CO2 factor of natural gas | Italian National Inventory Report (ISPRA) country-specific factor; cross-check against IPCC 2006 defaults | Download the PDF | Per MJ (LHV); narrow distribution | **Licence OK** (ISPRA, CC BY 4.0); exact table to locate |
| Gas origin mix for Italy (pipeline countries, LNG by origin) | Official: MASE gas balance; secondary: [ARERA/press figures](https://en.ilsole24ore.com/art/transmed-gas-arrived-20-billion-cubic-metres-2025-heres-how-much-algeria-weighs-italian-flows-AIPiuy9B) | MASE download | Shares by origin for recent years; the year-to-year shift (e.g. the growth in LNG) becomes the uncertainty in the mix | **Licence OK, data not yet located**: [MASE legal notes](https://www.mase.gov.it/portale/note-legali-e-informativa-privacy): CC BY 4.0 unless otherwise stated. The statistics portal (sisen.mase.gov.it) is rendered by script and could not be read automatically, so the table must be found manually |
| Methane intensity by producing country | [IEA Methane Tracker database](https://www.iea.org/data-and-statistics/data-product/methane-tracker-database) | Download the dataset | Convert emissions per country to leakage per unit of gas delivered; cross-check against measurement-based estimates. Reported spreads are wide → wide distributions | **CHECK, licence conflict**: the download page says CC BY-SA 4.0 for the datasets; the data-tool page says CC BY 4.0; the [IEA terms](https://www.iea.org/terms) exclude standalone datasets from CC BY 4.0. **Working assumption: CC BY-SA 4.0** (the stricter one). Release May 2026 (2025 data), CSV, free IEA account needed. The pages describe absolute emissions; an intensity is not mentioned, so leakage rates would need production volumes. An alternative or cross-check source is needed |
| Processing, pipeline transport (distance-dependent) and the LNG chain (liquefaction, shipping, regasification) | [JEC Well-to-Wheels v5 (JRC121213)](https://publications.jrc.ec.europa.eu/repository/handle/JRC121213); [v4a WTT report](https://publications.jrc.ec.europa.eu/repository/bitstream/JRC85326/wtt_report_v4a_april2014_pubsy.pdf) for structure | Download the PDF and appendix spreadsheets | Energy use and emissions per MJ per pathway step; pathways mapped to Italian origins | **CHECK**: identifiers confirmed: WTT v5 = EUR 30269 EN, DOI 10.2760/959137 (JRC119036); WTW v5 = EUR 30284 EN, DOI 10.2760/100379 (JRC121213). The repository says "all rights reserved, unless otherwise indicated", so the PDF's own front matter decides. No v5 spreadsheet is listed on the record; the JEC v5 page refused automated access (HTTP 429). Gas pathway tables not yet seen |
| Plant infrastructure | Literature | — | Expected to be small; include it with a wide range rather than ignore it | **GAP** |

## 4. Background emission factors (replace ecoinvent)

These are shared across systems and sampled once per Monte Carlo run (section 2).

| Material or process | Source | Processing | Status |
|---|---|---|---|
| Steel (primary blast furnace, electric arc furnace) | [worldsteel Sustainability Indicators 2025](https://worldsteel.org/wp-content/uploads/Sustainability-Indicators-2025.pdf) (factors by production route) | Mix of production routes by use (tower steel vs recycled share); note the 2025 scope change to GHG and upstream mining | **OK** with attribution; confirm which scope the values use |
| Primary aluminium | [International Aluminium Institute, primary GHG intensity](https://international-aluminium.org/statistics/greenhouse-gas-emissions-primary-aluminium/) | Cradle-to-gate; global vs China split for PV frames | **OK**: credit to IAI required |
| Cement and concrete | [GCCA GNR](https://gccassociation.org/gnr/) public reports | Clinker factor × clinker ratio × cement content of the foundation concrete mix | **CHECK**: a current European clinker figure is not yet found |
| Copper, glass, glass fibre and epoxy composites, solar glass, silver | Industry associations / peer-reviewed literature | — | **GAP**: composites matter for wind blades; needs a literature search |
| Fallback for any gap | [EXIOBASE 3](https://zenodo.org/records/15689391) (multi-regional input-output) | Sector factors used for hybrid gap-filling; flagged as lower-quality data | **CHECK**: CC BY-SA, so derived data we publish would have to carry the same licence |
| Characterisation factors | IPCC AR6 WG1 Ch. 7, Table 7.15 (GWP100) | Applied in a minimal custom Brightway biosphere and method (CO2, CH4 fossil and non-fossil, N2O, SF6) | **OK**: confirm values in the primary table before use |

**Design proposal:** build a small project-owned biosphere and LCIA method in Brightway instead of
`bw2io`'s default biosphere, so the project has no dependency on an ecoinvent-derived flow list.

## 5. Feasibility verdict

- **Gas:** feasible. Results are driven by η, combustion CO2 and upstream methane, which all have open
  sources. The main uncertainty is the origin mix and leakage, which is exactly what the Monte Carlo should
  show.
- **Wind:** feasible. Material inventories are public and Italian capacity factors are available. The weak
  points are composite and cement factors, and Terna's terms of use.
- **PV:** feasible if the IEA PVPS foreground quantities can be used without their ecoinvent links. This is
  the **highest-priority check**, because PV results depend heavily on the upstream energy used to make
  silicon.
- **Quality statement for the report:** a parameterised, open-data, simplified LCA. The open background
  factors are coarser than ecoinvent, and this is quantified, not hidden. The joint Sobol analysis reports
  how much of the uncertainty comes from them.

## 6. Licence check results (2026-11-24, from the sources' own pages)

| Source | Licence found | Consequence |
|---|---|---|
| ISPRA | CC BY 4.0 (site legal notes) | Usable and publishable with attribution |
| MASE | CC BY 4.0 (site legal notes) | Usable; data table still to locate |
| Eurostat | CC BY 4.0 (copyright notice); state changes, add disclaimer | Replaces Terna for national capacity factors |
| Ember | CC BY 4.0 (Creative Commons page) | Usable and publishable with attribution |
| PVGIS (JRC) | Commission reuse policy, attribution | Usable |
| IEA Methane Tracker | Conflict: CC BY-SA 4.0 vs CC BY 4.0 | Treat as CC BY-SA: anything derived from it that we publish carries CC BY-SA |
| Terna | Not found | Avoid; use only if the terms are clarified |
| IEA PVPS 2026 LCI | **CC BY-NC-SA 4.0; text- and data-mining prohibited; no use for developing AI** (report p. 5) | **Blocker for PV**: automated use is on hold until the authors clarify, or the tables are transcribed manually. Format: EcoSpold-v1 X-sheets linked to UVEK/KBOB (BAFU:2025) background, not ecoinvent 3 |
| ISPRA 413/2025 report | "Riproduzione autorizzata citando la fonte" | Usable; Table 1.2 = natural-gas CO2 factor per TJ |
| JEC WTW v5 | "All rights reserved unless otherwise indicated" (repository) | Read the PDF's front matter; numbers can still be cited as facts, but the tables must not be redistributed |

## 7. Pipeline status (2026-11-24)

| Script | Source | Output in `data/processed/` | Status |
|---|---|---|---|
| `src/bw_foundation.py` | GHG Protocol AR6 GWP table | Brightway biosphere + GWP100 method (from `gwp100_ar6.csv`) | Done, self-test passes |
| `src/data/eurostat.py` | Eurostat `nrg_inf_epcrw`, `nrg_bal_peh` | `eurostat_it_capacity_factors.csv` (wind, PV, by year, mid-year capacity) | Done |
| `src/data/ember.py` | Ember yearly global CSV | `ember_grid_co2_intensity.csv` (China, Italy, World and others) | Done; direct vs life cycle still to confirm |
| `src/data/pvgis.py` | PVGIS 5.3 + GISCO NUTS-2 | `pvgis_it_yield.csv` (0.25-degree grid, loss = 0) | Done: 527 points, 0 failed |

**PV source decision:** the IEA PVPS **2020** report (T12-19:2020) replaces the 2026 edition, whose
licence forbids text- and data-mining. See `decision-log.md`.

## 8. Next actions (in priority order)

1. Extract text from the downloaded IEA PVPS 2026 report and the ISPRA 413/2025 report: licence pages,
   ecoinvent linkage, inventory tables, CCGT efficiency table. Needs a PDF text extractor in the venv
   (`pypdf`, pure Python): **ask before installing**.
2. Download and inspect the IEA PVPS LCI Excel file (a small file): **ask before downloading**.
3. Get the JEC WTT v5 PDF (EUR 30269 EN) manually or retry later; alternatives for the gas chain: the
   JEC v4a appendix spreadsheets.
4. Find a methane-intensity source with a clear licence to cross-check the IEA data.
5. Find the MASE gas import table by origin manually.
6. Literature search for composites, copper and glass factors (GAPs).
7. Then write the `fetch_*` / `process_*` scripts and the manifest, starting with PVGIS, Ember and
   Eurostat (all OK).
