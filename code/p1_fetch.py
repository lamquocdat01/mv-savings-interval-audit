"""N01 P1 — tải: BDG2 raw electricity (Git LFS), UCI ElectricityLoadDiagrams20112014, NOAA GHCN-D Lisboa (TAVG/TMAX/TMIN 2011–2014).
UA trung thực, robots.txt, không email/cookie. Ghi sha256 + kích thước vào _data/N01/p1_fetch_log.csv"""
import hashlib, csv, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import s0_lit as L
D = pathlib.Path(r"D:/NEW60/_data/N01")
JOBS = [("bdg2_raw/electricity_raw.csv", "https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/master/data/meters/raw/electricity.csv", None),
        ("uci/electricityloaddiagrams20112014.zip", "https://archive.ics.uci.edu/static/public/321/electricityloaddiagrams20112014.zip", None),
        ("uci/ghcnd_PO000008535_2011_2014.csv", "https://www.ncei.noaa.gov/access/services/data/v1",
         {"dataset": "daily-summaries", "stations": "PO000008535", "startDate": "2011-01-01", "endDate": "2014-12-31", "dataTypes": "TAVG,TMAX,TMIN", "format": "csv", "units": "metric"})]
log = []
for rel, url, params in JOBS:
    p = D / rel; p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        log.append(dict(file=rel, url=url, status="CACHED", bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest())); continue
    st, r = L.get(url, params=params)
    if st == "OK":
        p.write_bytes(r.content)
    log.append(dict(file=rel, url=url, status=st, bytes=len(r.content) if r is not None else 0,
                    sha256=hashlib.sha256(r.content).hexdigest() if st == "OK" else "", time=time.strftime("%Y-%m-%dT%H:%M:%S")))
with open(D / "p1_fetch_log.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=sorted({k for d in log for k in d})); w.writeheader(); w.writerows(log)
for d in log: print(d)
