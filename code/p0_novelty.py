"""N01 P0 Việc 2 — novelty scan: OpenAlex (2019–2026) theo cụm từ + bài trích Touzani 2019 / Gondian 2026 + Frontier DB.
UA trung thực, không email, ≥ 1 s/lần gọi API. Đầu ra: lit/novelty_raw_N01.csv (tất cả), lit/novelty_filtered_N01.csv (đã chấm điểm từ khoá).
"""
import time, json, re, pathlib, requests, pandas as pd
UA = "NEW60-research-fetch/0.1 (academic literature review)"
LIT = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/lit")
S = requests.Session(); S.headers.update({"User-Agent": UA})
QUERIES = [
    "energy savings uncertainty measurement and verification",
    "measurement and verification baseline model uncertainty",
    "avoided energy use uncertainty",
    "savings uncertainty prediction interval building energy",
    "fractional savings uncertainty",
    "coverage prediction interval building energy baseline",
    "conformal prediction building energy",
    "non-routine events measurement and verification",
    "ASHRAE Guideline 14 uncertainty",
    "IPMVP Option C uncertainty",
    "autocorrelation savings uncertainty building",
    "Bayesian measurement and verification energy savings",
    "counterfactual baseline energy savings smart meter uncertainty",
    "automated measurement and verification M&V 2.0",
]
TOUZANI_DOI = "10.1016/j.enbuild.2019.03.041"
GONDIAN_TITLE = "Validation of methods to estimate the uncertainty"
log = []


def api(params, path="works"):
    time.sleep(1.1)
    for k in range(3):
        try:
            r = S.get(f"https://api.openalex.org/{path}", params=params, timeout=60)
            log.append(dict(path=path, params=json.dumps(params)[:200], status=r.status_code))
            if r.status_code == 200: return r.json()
            if r.status_code in (429, 500, 502, 503): time.sleep(10); continue
            return None
        except requests.RequestException as e:
            log.append(dict(path=path, params=json.dumps(params)[:200], status=type(e).__name__)); time.sleep(10)
    return None


def abstract(w):
    inv = w.get("abstract_inverted_index") or {}
    if not inv: return ""
    pos = sorted((p, t) for t, ps in inv.items() for p in ps)
    return " ".join(t for _, t in pos)


def row(w, source):
    return dict(openalex_id=w["id"].split("/")[-1], doi=(w.get("doi") or "").replace("https://doi.org/", ""),
                year=w.get("publication_year"), title=w.get("title") or "", venue=((w.get("primary_location") or {}).get("source") or {}).get("display_name", ""),
                cited_by=w.get("cited_by_count", 0), oa_status=(w.get("open_access") or {}).get("oa_status", ""),
                oa_url=(w.get("open_access") or {}).get("oa_url") or "", abstract=abstract(w)[:3000], source=source)


def main():
    rows = []
    for q in QUERIES:
        for page in (1, 2):
            j = api({"search": q, "filter": "publication_year:2019-2026", "per-page": 50, "page": page})
            if not j: break
            rows += [row(w, f"q:{q}") for w in j["results"]]
    t = api({"filter": f"doi:{TOUZANI_DOI}"})
    tid = t["results"][0]["id"].split("/")[-1] if t and t["results"] else None
    if tid:
        for page in (1, 2, 3, 4):
            j = api({"filter": f"cites:{tid}", "per-page": 50, "page": page})
            if not j or not j["results"]: break
            rows += [row(w, "cites:Touzani2019") for w in j["results"]]
    g = api({"search": GONDIAN_TITLE, "filter": "publication_year:2025-2026", "per-page": 5})
    gid = None
    for w in (g or {}).get("results", []):
        if (w.get("title") or "").lower().startswith(GONDIAN_TITLE.lower()):
            gid = w["id"].split("/")[-1]; rows.append(row(w, "self:Gondian2026"))
    if gid:
        j = api({"filter": f"cites:{gid}", "per-page": 50})
        rows += [row(w, "cites:Gondian2026") for w in (j or {}).get("results", [])]
    df = pd.DataFrame(rows)
    df = df.groupby("openalex_id", as_index=False).agg({**{c: "first" for c in df.columns if c not in ("openalex_id", "source")},
                                                       "source": lambda s: ";".join(sorted(set(s)))})
    # Frontier DB (đã có sẵn, journal 2024+)
    try:
        fw = pd.read_parquet(r"D:/NEW60/_data/frontier/works.parquet")
        txt = (fw.title.fillna("") + " " + fw.get("abstract", pd.Series("", index=fw.index)).fillna("")).str.lower()
        m = txt.str.contains(r"measurement and verification|savings uncertaint|avoided energy|ashrae guideline 14|ipmvp|non-routine", regex=True)
        f = fw[m]
        idcol = "openalex_id" if "openalex_id" in f.columns else ("id" if "id" in f.columns else None)
        add = []
        for _, r in f.iterrows():
            oid = str(r.get(idcol, "")).split("/")[-1] if idcol else ""
            if oid and oid in set(df.openalex_id): continue
            add.append(dict(openalex_id=oid, doi=str(r.get("doi", "") or "").replace("https://doi.org/", ""), year=r.get("publication_year", r.get("year")),
                            title=r.get("title", ""), venue=r.get("venue", r.get("venue_name", "")), cited_by=r.get("cited_by_count", 0),
                            abstract=str(r.get("abstract", "") or "")[:3000], source="frontier_db"))
        df = pd.concat([df, pd.DataFrame(add)], ignore_index=True)
        log.append(dict(path="frontier_db", params=f"rows_matched={len(f)} added={len(add)}", status="OK"))
    except Exception as e:
        log.append(dict(path="frontier_db", params="", status=repr(e)[:150]))
    df.to_csv(LIT / "novelty_raw_N01.csv", index=False)
    # chấm điểm từ khoá (lọc trước khi LLM đọc)
    txt = (df.title.fillna("") + " " + df.abstract.fillna("")).str.lower()
    K = {"mv": r"measurement and verification|m&v|\bm ?& ?v\b|ipmvp|option c|guideline 14",
         "sav": r"saving|avoided energy",
         "unc": r"uncertaint|prediction interval|confidence interval|coverage|credible interval|conformal",
         "real": r"\d{2,5} (commercial |residential |real |)(buildings|meters|homes|households|sites)",
         "nre": r"non-routine|nonroutine"}
    for k, p in K.items(): df[f"k_{k}"] = txt.str.contains(p, regex=True).astype(int)
    df["score"] = 2 * df.k_mv + 2 * df.k_unc + df.k_sav + df.k_real + df.k_nre + df.source.str.contains("cites").astype(int)
    keep = df[(df.score >= 3) | df.source.str.contains("cites")].sort_values(["score", "cited_by"], ascending=False)
    keep.drop(columns=["abstract"]).to_csv(LIT / "novelty_filtered_N01.csv", index=False)
    keep[["openalex_id", "abstract"]].to_csv(LIT / "_novelty_filtered_abstracts.csv", index=False)
    pd.DataFrame(log).to_csv(LIT / "novelty_api_log.csv", index=False)
    print("raw", len(df), "filtered", len(keep), "touzani_id", tid, "gondian_id", gid)
    print(keep.source.str.split(";").explode().value_counts().head(20))


if __name__ == "__main__":
    main()
