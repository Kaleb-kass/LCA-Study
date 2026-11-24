# Checklist before this repository is made public

Assessment on 2026-11-24 of what the repository contains. **The repository is private. Do not flip it to public
without going through this list, because making a repository public also exposes its whole history.**

## What was checked and is considered safe to publish
| Content | Why it is considered safe | Condition |
|---|---|---|
| `results/` (28 CSV files, 0.4 MB) | Output of our own model run on open data; no raw third-party files | Attributions below stay in place |
| `report/main.pdf` and its LaTeX source | Our own text and figures; third-party material only as cited numbers | Marked "Preprint, not yet peer reviewed"; check the policy of any journal/university you later submit to (most allow preprints) |
| `data/processed/` | Parameter table with sources, small processed tables, hand-transcribed values (Vestas, ISPRA, IPCC) | Numbers are facts quoted with citation; the source PDFs are **not** in the repository |
| `figures/`, explorer | Our own figures; Plotly.js is MIT (licence in its header) | |
| Raw downloads, environment, compiler, Brightway data | Not tracked (see `.gitignore`) | Keep it that way |
| Restricted sources | The IEA PVPS 2026 inventories (CC BY-NC-SA 4.0, no text/data mining) and any ecoinvent data are **not** used and not included | Never add them |
| Personal data | Commits use the GitHub no-reply address; no personal email, phone or student ID in any tracked file | Re-run the scan below |

## Attributions that must remain
Eurostat requires modifications to be stated and a non-responsibility disclaimer; Ember, the IEA LNG report and
Eurostat are CC BY 4.0 (credit required); PVGIS data are provided as is; the International Aluminium Institute
must be credited as owner of its datasets. The wording is in the manuscript ("Data attributions and disclaimer")
and in the README ("Attributions and disclaimer").

## Re-check immediately before going public
1. Scan every commit for personal strings, tokens and local paths (the earlier scan found none):
   `git grep -i -E "gmail|password|ghp_|C:.Users" $(git rev-list main)` and read each hit.
2. Re-read `docs/BRIEF.md` and `docs/decision-log.md` (planning notes; they mention other personal projects).
3. Confirm the licence statement in the README still matches the files and that no restricted file has been added.
4. Decide whether the author name and affiliation in the manuscript should be public.
5. Decide about the website: linking to this repository from a website needs separate approval (project brief).

## If you decide to hide the results and/or the PDF when going public
Changing the visibility keeps all history, so removing a file from the latest commit is **not enough**. Use a
clean copy instead of flipping this repository:
```powershell
# 1. new empty folder with only the files you choose to publish (edit the excluded paths)
git -C . archive --format=zip -o ..\LCA-Study-public.zip HEAD
# unzip it, delete the excluded paths (for example results\ and report\main.pdf), then:
git init; git add -A; git commit -m "Initial public release"
# 2. create a NEW repository on GitHub and push that single commit there; keep this repository private
```
The manuscript number macros need `results/`, so a public copy without `results/` cannot rebuild the PDF; say so
in its README. Links in the README to removed files must be removed too.
