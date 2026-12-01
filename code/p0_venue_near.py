"""N01 P0 Việc 5 — 5 bài 2024–2026 gần N01 nhất ở mỗi venue (Frontier DB works.parquet), chấm điểm cụm từ trên title+abstract."""
import pandas as pd, re, pathlib
P0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/P0")
w = pd.read_parquet(r"D:/NEW60/_data/frontier/works.parquet")
VEN = ["Energy and Buildings", "Applied Energy", "Building and Environment", "Energy", "Energy and AI", "Sustainable Cities and Society"]
TERMS = {r"measurement and verification|\bm&v\b|ipmvp": 3, r"savings? (estimation|uncertaint|verification)|energy savings": 2, r"baseline (model|period|energy)|counterfactual": 2,
         r"uncertaint|prediction interval|confidence interval|coverage|conformal|probabilistic": 2, r"non-routine|retrofit": 1, r"meter|metered|smart meter": 1, r"commercial building|building energy": 1}
rows = []
for v in VEN:
    x = w[(w.venue_name == v) & (w.year >= 2024)].copy()
    t = (x.title.fillna("") + " " + x.abstract.fillna("")).str.lower()
    x["score"] = sum(t.str.contains(p, regex=True).astype(int) * s for p, s in TERMS.items())
    x["pct_abstract_venue"] = round(x.has_abstract.mean() * 100, 1)
    top = x.sort_values(["score", "cited_by_count"], ascending=False).head(5)
    rows += [dict(venue=v, year=r.year, title=r.title, doi=str(r.doi).replace("https://doi.org/", ""), score=r.score, cited_by=r.cited_by_count,
                  has_abstract=r.has_abstract, pct_abstract_venue=r.pct_abstract_venue) for r in top.itertuples()]
d = pd.DataFrame(rows); d.to_csv(P0 / "venue_near_papers_N01.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120); print(d[["venue", "year", "score", "title", "doi"]].to_string(index=False))
