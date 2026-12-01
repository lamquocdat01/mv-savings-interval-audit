"""N01 S0 — B4: tìm bản OA của 3 bài đối thủ qua OpenAlex, tải PDF OA (robots.txt, UA trung thực, không email/cookie).
Đầu ra: 99 Ref/N01/*.pdf, _data/N01/fulltext/*.txt, s0/lit_fetch_log.csv
"""
import sys, time, json, csv, pathlib, urllib.robotparser, requests
from urllib.parse import urlsplit, quote
UA = "NEW60-research-fetch/0.1 (academic literature review)"
REF = pathlib.Path(r"D:/NEW60/99 Ref/N01"); REF.mkdir(parents=True, exist_ok=True)
TXT = pathlib.Path(r"D:/NEW60/_data/N01/fulltext"); TXT.mkdir(parents=True, exist_ok=True)
S0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/s0")
PAPERS = [
    ("Touzani_2019", "Evaluation of methods to assess the uncertainty in estimated energy savings", 2019),
    ("Lindelof_2018", "Bayesian verification of an energy conservation measure", 2018),
    ("Rouchier_2025", "Bayesian workflow for building energy use prediction: Application with hybrid ES+ARMA models", 2025),
]
S = requests.Session(); S.headers.update({"User-Agent": UA})
_rp, _last = {}, {}

def allowed(url):
    u = urlsplit(url); k = f"{u.scheme}://{u.netloc}"
    if k not in _rp:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = S.get(k + "/robots.txt", timeout=30)
            if r.status_code >= 400: rp.parse([])
            else: rp.parse(r.text.splitlines())
        except Exception:
            rp.parse(["User-agent: *", "Disallow: /"])
        _rp[k] = rp
    return _rp[k].can_fetch(UA, url)

def get(url, **kw):
    if not allowed(url): return "ROBOTS_DISALLOW", None
    h = urlsplit(url).netloc
    dt = time.time() - _last.get(h, 0)
    if dt < 3: time.sleep(3 - dt)
    _last[h] = time.time()
    try:
        r = S.get(url, timeout=90, **kw)
    except Exception as e:
        return f"NET_ERR {type(e).__name__}", None
    return ("OK" if r.status_code == 200 else f"HTTP_{r.status_code}"), r

def main():
    log = []
    for key, title, year in PAPERS:
        st, r = get("https://api.openalex.org/works", params={"search": title, "per-page": 5})
        if st != "OK":
            log.append(dict(key=key, step="openalex", status=st)); continue
        best = None
        for w in r.json().get("results", []):
            if abs((w.get("publication_year") or 0) - year) <= 1 and title.lower()[:40] in (w.get("title") or "").lower():
                best = w; break
        if best is None:
            log.append(dict(key=key, step="openalex", status="NO_MATCH")); continue
        doi = best.get("doi"); oa = best.get("open_access", {})
        locs = [l for l in best.get("locations", []) if l.get("pdf_url")]
        log.append(dict(key=key, step="openalex", status="MATCH", doi=doi, title=best.get("title"),
                        is_oa=oa.get("is_oa"), oa_status=oa.get("oa_status"),
                        pdf_urls=" | ".join(l["pdf_url"] for l in locs),
                        landing=" | ".join((l.get("landing_page_url") or "") for l in best.get("locations", []))))
        got = False
        for l in locs:
            st, rr = get(l["pdf_url"])
            ok = st == "OK" and rr.content[:4] == b"%PDF"
            log.append(dict(key=key, step="pdf", status=st if not (st == "OK" and not ok) else "NOT_PDF", url=l["pdf_url"],
                            version=l.get("version"), license=l.get("license")))
            if ok:
                (REF / f"{key}.pdf").write_bytes(rr.content); got = True; break
        if not got:
            log.append(dict(key=key, step="pdf", status="NO_OA_PDF_DOWNLOADED"))
    keys = sorted({k for d in log for k in d})
    with open(S0 / "lit_fetch_log.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=keys); wr.writeheader(); wr.writerows(log)
    for d in log: print({k: v for k, v in d.items() if v not in (None, "")})

if __name__ == "__main__":
    main()
