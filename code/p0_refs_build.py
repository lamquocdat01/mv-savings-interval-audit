"""N01 P0 Việc 6 — dựng lit/refs.bib từ metadata OpenAlex (theo DOI, hoặc theo tựa khi chưa chắc DOI). Kiểm độc lập ở verify_refs.py (Crossref)."""
import time, re, json, pathlib, requests, unicodedata
UA = "NEW60-research-fetch/0.1 (academic literature review)"
LIT = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/lit")
S = requests.Session(); S.headers.update({"User-Agent": UA})
BY_DOI = ["10.1016/j.enbuild.2019.03.041", "10.48550/arxiv.2607.25382", "10.3390/en15103534", "10.2139/ssrn.5333168",
          "10.1016/j.enbuild.2018.04.005", "10.1016/j.apenergy.2026.127784", "10.1016/j.enbuild.2026.117318", "10.1016/j.enbuild.2026.117664",
          "10.1016/j.energy.2025.139292", "10.1016/j.enbuild.2021.111054", "10.20357/b7hs42", "10.20357/b71w20", "10.1016/j.rser.2020.110027",
          "10.1016/j.buildenv.2024.112346", "10.2307/1913610", "10.2307/2297912", "10.1080/01621459.1972.10481224", "10.1080/01621459.1927.10502953",
          "10.1198/016214506000001437", "10.1080/01621459.2017.1307116", "10.1214/23-aos2276", "10.3390/en14051481", "10.1088/1361-6501/aebdbc"]
# DOI đã tìm qua tìm kiếm OpenAlex (30-11) → cố định để tái lập; CWZ dùng bản JASA (OpenAlex search chỉ trả bản arXiv 1712.09089)
BY_DOI += ["10.1038/s41597-020-00712-x", "10.1080/10789669.2000.10391247", "10.1109/tsg.2011.2145010", "10.1016/j.apenergy.2016.04.049",
           "10.1016/j.enbuild.2018.02.009", "10.1080/01621459.2021.1920957", "10.48550/arxiv.1712.09089"]
BY_TITLE = []  # Ruch 1999, Lindelöf 2017: không tìm được DOI qua OpenAlex → chưa đưa vào
STANDARDS = [
    ("ashrae2023g14", "@techreport{ashrae2023g14,\n  title = {ASHRAE Guideline 14-2023: Measurement of Energy, Demand, and Water Savings},\n  institution = {ASHRAE},\n  year = {2023},\n  url = {https://www.ashrae.org/technical-resources/standards-and-guidelines},\n  note = {Tiêu chuẩn, không có DOI; năm 2023 theo Gondian 2026 (p.2); nội dung Annex B: UNVERIFIED}\n}"),
    ("evo2022ipmvp", "@techreport{evo2022ipmvp,\n  title = {International Performance Measurement and Verification Protocol (IPMVP) Core Concepts},\n  institution = {Efficiency Valuation Organization},\n  year = {2022},\n  url = {https://evo-world.org/en/products-services-mainmenu-en/protocols/ipmvp},\n  note = {Không có DOI; năm theo Gondian 2026 (p.2) \"EVO, 2022\": UNVERIFIED}\n}"),
]


def api(url, params=None):
    for k in range(4):
        time.sleep(1.5 + 5 * k)
        try:
            r = S.get(url, params=params, timeout=60)
        except requests.RequestException:
            continue
        if r.status_code == 200: return r.json()
        if r.status_code not in (429, 500, 502, 503): return None
    return None


def fold(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()


def bibkey(w):
    a = w["authorships"][0]["author"]["display_name"].split()[-1] if w.get("authorships") else "anon"
    t = re.sub(r"[^a-z]", "", fold((w.get("title") or "x").split()[0].lower()))
    return f"{re.sub(r'[^a-z]', '', fold(a).lower())}{w.get('publication_year')}{t}"


YEAR_FIX = {"10.1016/j.buildenv.2024.112346": 2025}  # OpenAlex 2024 (online), Crossref issued 2025 → theo Crossref (verify_refs 30-11)


def entry(w):
    doi = (w.get("doi") or "").replace("https://doi.org/", "")
    if doi in YEAR_FIX: w = dict(w, publication_year=YEAR_FIX[doi])
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")
    b = w.get("biblio") or {}
    auth = " and ".join(fold(a["author"]["display_name"]) for a in w.get("authorships", []))
    typ = "article"
    fields = dict(title=w.get("title"), author=auth, journal=src, year=w.get("publication_year"), volume=b.get("volume"),
                  pages=f"{b.get('first_page')}--{b.get('last_page')}" if b.get("first_page") and b.get("last_page") else b.get("first_page"), doi=doi)
    body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields.items() if v)
    return f"@{typ}{{{bibkey(w)},\n{body}\n}}", doi


def main():
    out, log = [], []
    for d in BY_DOI:
        w = api(f"https://api.openalex.org/works/doi:{d}")
        if not w: log.append(dict(q=d, status="NOT_FOUND")); continue
        e, doi = entry(w); out.append(e); log.append(dict(q=d, status="OK", doi=doi, title=w["title"]))
    for t, y in BY_TITLE:
        j = api("https://api.openalex.org/works", {"search": t, "filter": f"publication_year:{y-1}-{y+1}", "per-page": 5})
        hit = None
        for w in (j or {}).get("results", []):
            a = re.sub(r"\W+", " ", fold(w.get("title") or "").lower()).strip(); b = re.sub(r"\W+", " ", fold(t).lower()).strip()
            if a[:50] == b[:50] and w.get("doi"):
                hit = w; break
        if not hit: log.append(dict(q=t, status="NO_MATCH")); continue
        e, doi = entry(hit); out.append(e); log.append(dict(q=t, status="OK", doi=doi, title=hit["title"]))
    out += [s for _, s in STANDARDS]
    (LIT / "refs.bib").write_text("\n\n".join(out) + "\n", encoding="utf-8")
    json.dump(log, open(LIT / "refs_build_log.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for l in log: print(l["status"], l.get("doi", ""), "|", (l.get("title") or l["q"])[:90])
    print("entries:", len(out))


if __name__ == "__main__":
    main()
