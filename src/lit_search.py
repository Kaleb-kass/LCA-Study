"""Reproducible literature search against OpenAlex (open scholarly index, no login).

Runs the queries below, de-duplicates by DOI/title and writes
  docs/literature-search.csv   one row per paper (title, year, venue, citations, DOI, queries); no abstracts
  data/raw/literature/openalex_search_with_abstracts.csv   same plus abstracts (local only, git-ignored)
  docs/literature-queries.csv  query text, filter, number of hits returned
Search date and index are recorded in the files. Only public metadata is requested; no personal
information is sent.

Run:  .\\env\\Scripts\\python.exe src\\lit_search.py
"""
import datetime as dt
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.openalex.org/works"
FROM_DATE = "2005-01-01"
PER_QUERY = 25
QUERIES = {
    "Q1": "comparative life cycle assessment uncertainty correlated Monte Carlo",
    "Q2": "life cycle assessment global sensitivity analysis Sobol indices",
    "Q3": "life cycle assessment SHAP explainable machine learning",
    "Q4": "life cycle assessment machine learning surrogate model uncertainty",
    "Q5": "life cycle assessment value of information decision uncertainty",
    "Q6": "life cycle assessment ranking robustness rank acceptability",
    "Q7": "sensitivity analysis of the difference between alternatives life cycle assessment shared parameters",
    "Q8": "life cycle assessment electricity generation uncertainty photovoltaic wind natural gas Monte Carlo comparison",
    "Q9": "Shapley effects dependent inputs global sensitivity life cycle assessment",
    "Q10": "parameterized life cycle assessment Sobol Brightway",
    "Q11": "surrogate model extrapolation Sobol sensitivity indices machine learning accuracy",
    "Q12": "SHAP versus Sobol sensitivity indices comparison explainable machine learning",
}


def abstract_from_index(inv):
    if not inv:
        return ""
    pos = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


def main():
    rows, qrows = {}, []
    for qid, q in QUERIES.items():
        for attempt in range(6):  # back off politely on HTTP 429
            r = requests.get(API, params={
                "search": q, "per-page": PER_QUERY,
                "filter": f"from_publication_date:{FROM_DATE},type:article|preprint|review",
                "select": "id,doi,title,publication_year,primary_location,cited_by_count,abstract_inverted_index,type",
            }, headers={"User-Agent": "lca-study-literature-search"}, timeout=60)
            if r.status_code != 429:
                break
            time.sleep(10 * (attempt + 1))
        r.raise_for_status()
        res = r.json()["results"]
        qrows.append({"query_id": qid, "query": q, "from_date": FROM_DATE, "returned": len(res),
                      "total_matches": r.json()["meta"]["count"]})
        for w in res:
            key = (w.get("doi") or w["title"] or w["id"]).lower()
            loc = (w.get("primary_location") or {}).get("source") or {}
            row = rows.setdefault(key, {
                "title": w["title"], "year": w["publication_year"], "venue": loc.get("display_name", ""),
                "cited_by": w["cited_by_count"], "doi": w.get("doi") or "", "type": w["type"],
                "abstract": abstract_from_index(w.get("abstract_inverted_index")), "queries": []})
            row["queries"].append(qid)
        time.sleep(3)
    df = pd.DataFrame(rows.values())
    df["n_queries"] = df.queries.map(len)
    df["queries"] = df.queries.map(lambda q: ";".join(q))
    df = df.sort_values(["n_queries", "cited_by"], ascending=False)
    (ROOT / "docs").mkdir(exist_ok=True)
    # Abstracts are third-party text: kept locally (git-ignored) for screening, not committed or published.
    local = ROOT / "data" / "raw" / "literature"
    local.mkdir(parents=True, exist_ok=True)
    df.to_csv(local / "openalex_search_with_abstracts.csv", index=False)
    df.drop(columns=["abstract"]).to_csv(ROOT / "docs" / "literature-search.csv", index=False)
    q = pd.DataFrame(qrows)
    q["searched_on"] = dt.date.today().isoformat()
    q["index"] = "OpenAlex"
    q.to_csv(ROOT / "docs" / "literature-queries.csv", index=False)
    print(q[["query_id", "returned", "total_matches"]].to_string(index=False))
    print(f"\n{len(df)} unique papers -> docs/literature-search.csv")


if __name__ == "__main__":
    main()
