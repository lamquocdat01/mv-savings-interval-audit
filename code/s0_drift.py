"""N01 S0 — phân tích phụ: hướng của các lần trượt (claim vs tăng) và trôi mức 2017/2016 theo site (tập chính + mở rộng), ASH-t 12 tháng."""
import pandas as pd, numpy as np, pathlib
S0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/s0")
rows = []
for name, fn in (("main", "intervals_by_building.csv"), ("ext", "intervals_ext.csv")):
    x = pd.read_csv(S0 / fn); x = x[(x.variant == "main") & (x.period_m == 12)]
    for (m, sub), g in x.groupby(["method", "sub"]):
        if (m, sub) not in {("ASH", "t"), ("NW", "L4"), ("BAY", "AR1-1")}: continue
        rows.append(dict(set=name, method=m, n=len(g), coverage=g.contains0.mean(), miss_claim_lower_gt0=g.claim.mean(),
                         miss_upper_lt0=(g.upper < 0).mean()))
pd.DataFrame(rows).to_csv(S0 / "miss_direction_12m.csv", index=False, float_format="%.4f")
print(pd.DataFrame(rows).round(3).to_string())
x = pd.read_csv(S0 / "intervals_ext.csv"); a = x[(x.variant == "main") & (x.period_m == 12) & (x.method == "ASH") & (x["sub"] == "t")].copy()
a["sav_pct"] = a.savings / a.E_actual * 100
d = a.groupby("site_id").sav_pct.agg(n="size", median="median", q25=lambda s: s.quantile(.25), q75=lambda s: s.quantile(.75), sd="std")
# tỉ lệ phương sai savings% giữa site (ICC thô, ANOVA một chiều)
k = a.groupby("site_id"); msb = (k.size() * (k.sav_pct.mean() - a.sav_pct.mean()) ** 2).sum() / (k.ngroups - 1)
msw = ((a.sav_pct - k.sav_pct.transform("mean")) ** 2).sum() / (len(a) - k.ngroups)
n0 = (len(a) - (k.size() ** 2).sum() / len(a)) / (k.ngroups - 1)
icc = (msb - msw) / (msb + (n0 - 1) * msw)
d.to_csv(S0 / "drift_by_site_12m_ext.csv", float_format="%.3f")
print(d.round(2)); print("ICC thô savings% theo site (tập mở rộng, ASH 12 th):", round(icc, 3))
open(S0 / "drift_icc.txt", "w", encoding="utf-8").write(f"ICC_site_savings_pct_ext_ASH12m={icc:.4f}\nmedian_savings_pct_ext={a.sav_pct.median():.4f}\nIQR={a.sav_pct.quantile(.25):.3f},{a.sav_pct.quantile(.75):.3f}\n")
