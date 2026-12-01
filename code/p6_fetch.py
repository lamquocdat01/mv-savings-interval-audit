"""N01 P6 Việc 1.2 — tải GoiEner v1 raw.tzst (Zenodo 7362094) và kiểm MD5 theo export JSON của Zenodo; ghi cả SHA-256.
UA mặc định của requests, không cookie, không proxy. Lưu ngoài repo: _data/N01/N01_candidates/goiener/. Log: R1/goiener_fetch_log.csv."""
import requests, hashlib, pathlib, time, csv

D = pathlib.Path(r"D:/NEW60/_data/N01/N01_candidates/goiener"); R1 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/R1")
FILES = [("raw.tzst", "6af6b9f6baddf82b7a2a663186e1e1e4", 2027946839), ("metadata.csv", "1876a8fe4f0c22080e9c7936e1b0cfde", 5579767)]
R1.mkdir(exist_ok=True); rows = []
for fn, md5, size in FILES:
    p = D / (fn if fn != "metadata.csv" else "metadata_v1.csv"); t0 = time.time()
    if not (p.exists() and p.stat().st_size == size):
        r = requests.get(f"https://zenodo.org/records/7362094/files/{fn}?download=1", stream=True, timeout=600); r.raise_for_status()
        with open(p, "wb") as f:
            for c in r.iter_content(1 << 22): f.write(c)
    m, s = hashlib.md5(), hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""): m.update(c); s.update(c)
    rows.append(dict(file=fn, local=p.name, bytes=p.stat().st_size, md5=m.hexdigest(), md5_zenodo=md5, md5_ok=m.hexdigest() == md5, sha256=s.hexdigest(),
                     seconds=round(time.time() - t0), time=time.strftime("%Y-%m-%d %H:%M:%S")))
    print(rows[-1])
with open(R1 / "goiener_fetch_log.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
