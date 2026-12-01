"""Kiểm mọi số thập phân (dấu phẩy) trong P2_REPORT khớp một giá trị trong numbers.json (giá trị, ×100, hoặc trị tuyệt đối) sau làm tròn cùng số chữ số."""
import re, json, pathlib
P2 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/P2")
N = json.load(open(P2 / "numbers.json", encoding="utf-8"))
vals = [v["value"] for v in N.values() if isinstance(v["value"], (int, float)) and not isinstance(v["value"], bool)]
txt = (P2 / "P2_REPORT_N01.md").read_text(encoding="utf-8")
txt = txt.split("## Bước kế tiếp")[0]
toks = re.findall(r"(?<![\w.])[−-]?\d+,\d+", txt)
CONST = {"0,05", "0,5", "0,3", "1,96", "0,95"}   # hằng số thiết kế ghi trong prereg
bad = []
for t in toks:
    if t.lstrip("−-") in CONST: continue
    x = float(t.replace("−", "-").replace(",", ".")); d = len(t.split(",")[1])
    ok = any(round(c, d) == round(abs(x), d) or round(c, d) == round(x, d) for v in vals for c in (v, v * 100, abs(v), abs(v) * 100))
    if not ok: bad.append(t)
print("số thập phân trong báo cáo:", len(toks), "| không khớp:", len(bad), bad)
