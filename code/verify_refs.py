"""Kiểm lit/refs.bib: mỗi DOI tra Crossref (DOI DataCite như arXiv/LBNL/SSRN-không-có → DataCite API); so tựa (tỉ lệ giống ≥ 0,90 sau chuẩn hoá) và năm
(khớp nếu năm bib ∈ {issued, published-print, published-online} của Crossref, hoặc publicationYear của DataCite). Mục không DOI phải có url.
Ghi lit/verify_refs_result.csv; in tỉ lệ khớp."""
import re, time, csv, sys, pathlib, unicodedata, difflib, requests
UA = "NEW60-research-fetch/0.1 (reference check)"
LIT = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/lit")
S = requests.Session(); S.headers.update({"User-Agent": UA})


def norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def get(url):
    for k in range(3):
        time.sleep(1.2 + 4 * k)
        try:
            r = S.get(url, timeout=60)
        except requests.RequestException:
            continue
        if r.status_code in (200, 404): return r
    return None


def parse_bib(p):
    txt = p.read_text(encoding="utf-8"); out = []
    for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n\}", txt, re.S):
        f = dict(re.findall(r"(\w+) = \{(.*)\}", m.group(3)))
        out.append(dict(type=m.group(1), key=m.group(2), **f))
    return out


def main():
    refs = parse_bib(LIT / "refs.bib"); rows = []
    keys = [r["key"] for r in refs]; dups = {k for k in keys if keys.count(k) > 1}
    for r in refs:
        doi = r.get("doi"); res = dict(key=r["key"], doi=doi or "", url=r.get("url", ""), bib_year=r.get("year"), bib_title=r.get("title"))
        if not doi:
            res.update(source="none", title_ratio="", year_ok="", match=bool(r.get("url")), note="không DOI — có url chính thức" if r.get("url") else "THIẾU DOI và url")
            rows.append(res); continue
        x = get(f"https://api.crossref.org/works/{doi}")
        if x is not None and x.status_code == 200:
            m = x.json()["message"]; title = (m.get("title") or [""])[0]
            years = {str(m.get(k, {}).get("date-parts", [[None]])[0][0]) for k in ("issued", "published-print", "published-online")}
            src = "crossref"
        else:
            y = get(f"https://api.datacite.org/dois/{doi}")
            if y is None or y.status_code != 200:
                res.update(source="none", title_ratio=0, year_ok=False, match=False, note="DOI không tìm thấy ở Crossref lẫn DataCite"); rows.append(res); continue
            a = y.json()["data"]["attributes"]; title = (a.get("titles") or [{}])[0].get("title", ""); years = {str(a.get("publicationYear"))}; src = "datacite"
        ratio = difflib.SequenceMatcher(None, norm(title), norm(r.get("title"))).ratio()
        yok = str(r.get("year")) in years
        res.update(source=src, registry_title=title, registry_years=";".join(sorted(years)), title_ratio=round(ratio, 3), year_ok=yok,
                   match=ratio >= 0.90 and yok, note="")
        rows.append(res)
    with open(LIT / "verify_refs_result.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=sorted({k for r in rows for k in r})); w.writeheader(); w.writerows(rows)
    n = len(rows); ok = sum(bool(r["match"]) for r in rows); nd = sum(1 for r in rows if r["doi"])
    okd = sum(1 for r in rows if r["doi"] and r["match"])
    print(f"Mục: {n} (có DOI {nd}, chỉ url {n - nd}); khoá trùng: {sorted(dups) or 'không'}")
    print(f"Khớp tựa+năm (mục có DOI): {okd}/{nd} = {okd / nd * 100:.1f} %; tổng gồm url: {ok}/{n} = {ok / n * 100:.1f} %")
    for r in rows:
        if not r["match"]: print("  KHÔNG KHỚP:", r["key"], r["doi"], r.get("title_ratio"), r.get("registry_years"), r["note"], "|", r.get("registry_title", "")[:80])


if __name__ == "__main__":
    main()
