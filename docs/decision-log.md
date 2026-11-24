# Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-11-24 | Study folder on C: (`Desktop\LCA-Study`); move to D: after the study is finished | C: is a fast, journaled SSD; D: is exFAT, a USB disk, and flagged "dirty" |
| 2026-11-24 | Isolated venv inside the project; Brightway data in `brightway-data/` via `lca_env.py` | A global install would upgrade numpy 1.26.4 to 2.x and could break other projects |
| 2026-11-24 | Verified isolation: global package list identical before and after (219 packages) | Proof, not a promise |
| 2026-11-24 | Global snapshots use `pip list --format=freeze`, not `pip freeze` | `pip freeze` crashes: the global Python has a stale editable install (`coppeliasim-robotics`) whose folder no longer exists. Left untouched |
| 2026-11-24 | `ecoinvent_interface` creates empty folders `%LOCALAPPDATA%\pylca\EcoinventInterface\{cache,secrets}` at import; the location cannot be changed | No data inside. Rule: never use its "permanent setting"; give credentials per session (`EI_USERNAME`, `EI_PASSWORD`) and set `EI_OUTPUT_PATH` to `data/raw/` for downloads |
| 2026-11-24 | `bw2calc` warns "No fast sparse solver found" | Fine for toy models. Installing `pypardiso` (pulls Intel MKL, a few hundred MB) may be worth it for ecoinvent-sized databases. Decide later, ask first |
| 2026-11-24 | Git repo is local-only, author email is the GitHub noreply address | Nothing can be pushed by accident; the personal email stays out of any future history |
| 2026-11-24 | No ecoinvent: open data only, every licence checked | The author has no ecoinvent access. Side benefit: the full model and inventory can be published, which ecoinvent-based studies cannot do |
| 2026-11-24 | Scope: natural-gas combined cycle, onshore wind, utility-scale PV, all in Italy; 1 kWh delivered to the grid | The three core systems from the brief |
| 2026-11-24 | Originality angles: (1) a joint, correlated uncertainty comparison of the three systems (P(rank reversal), side-by-side Sobol rankings); (2) a surrogate stress-test (ML against the analytic reduction, tested outside the training range, failures reported) | A first-pass search found Brightway + Sobol + surrogate work already published for single technologies (e.g. lca_algebraic, PV 2021). A full literature review must confirm these angles before the report claims them |
