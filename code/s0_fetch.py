"""N01 S0: tải weather.csv + LICENSE + metadata README từ repo chính thức BDG2 (buds-lab). UA trung thực, kiểm robots.txt."""
import sys, hashlib, time, urllib.robotparser, requests, pathlib
UA = "NEW60-research-fetch/0.1 (academic dataset download)"
OUT = pathlib.Path(r"D:/NEW60/_data/N01")
FILES = {
  "weather.csv": "https://media.githubusercontent.com/media/buds-lab/building-data-genome-project-2/master/data/weather/weather.csv",
  "LICENSE_BDG2.txt": "https://raw.githubusercontent.com/buds-lab/building-data-genome-project-2/master/LICENSE",
}
def allowed(url):
    from urllib.parse import urlsplit
    u = urlsplit(url); rp = urllib.robotparser.RobotFileParser()
    try:
        r = requests.get(f"{u.scheme}://{u.netloc}/robots.txt", headers={"User-Agent": UA}, timeout=30)
        if r.status_code >= 400: return True, f"robots HTTP {r.status_code} (không có → cho phép)"
        rp.parse(r.text.splitlines()); return rp.can_fetch(UA, url), "robots OK"
    except Exception as e: return False, f"robots lỗi {e}"
for name, url in FILES.items():
    ok, msg = allowed(url); print(name, msg, ok)
    if not ok: print("  BỎ QUA (robots)"); continue
    r = requests.get(url, headers={"User-Agent": UA}, timeout=120)
    print("  HTTP", r.status_code, len(r.content), "bytes")
    if r.status_code == 200:
        (OUT / name).write_bytes(r.content)
        print("  sha256", hashlib.sha256(r.content).hexdigest())
    time.sleep(3)
