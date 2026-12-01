"""N01 P0 Việc 2 (bổ sung): truy vấn nhắm trúng + abstract Crossref cho bài thiếu abstract. Ghi lit/novelty_extra_N01.csv"""
import time, re, json, html, pathlib, requests, pandas as pd
import p0_novelty as N
LIT = N.LIT
EXTRA = ["savings uncertainty real buildings pseudo-intervention", "energy savings estimation accuracy commercial buildings baseline period",
         "non-routine event detection building energy savings", "randomized measurement and verification",
         "uncertainty quantification energy savings building Building Data Genome", "year-to-year variability building energy consumption baseline",
         "savings verification probabilistic building", "out-of-sample prediction interval reliability building energy"]
rows = []
for q in EXTRA:
    j = N.api({"search": q, "filter": "publication_year:2019-2026", "per-page": 25})
    rows += [N.row(w, f"q2:{q}") for w in (j or {}).get("results", [])]
df = pd.DataFrame(rows).drop_duplicates("openalex_id")
df.to_csv(LIT / "novelty_extra_N01.csv", index=False)
N.pd.DataFrame(N.log).to_csv(LIT / "novelty_api_log_extra.csv", index=False)
print(len(df))
