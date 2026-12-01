"""N01 P6 Việc 6 — EWELD (descriptive, single city): công tơ qua L2 ở cả 2018 và 2019 (D0/scan_eweld_l2.csv), hai chiều, 12 tháng.
Coverage danh nghĩa ASH/NW/BAY và coverage khi áp nguyên QHAT_FIXED_N01 (BDG2, K0). Nhiệt độ: trạm W{k} của thành phố (°F → °C, trung bình ngày,
ngày cần ≥ 12 giờ có số liệu như weather_daily của BDG2; nội suy ≤ 3 ngày). Ghi R1/ewld/eweld_coverage.csv + eweld_intervals.csv.gz."""
import io, zipfile, pathlib, numpy as np, pandas as pd
from multiprocessing import Pool
import p1_common as U
import d0_scan as S

Z = pathlib.Path(r"D:/NEW60/_data/N01/N01_candidates/eweld/EWELD.zip"); OUT = U.ROOT / "R1" / "eweld"


def city_temp(z, k):
    w = pd.read_csv(io.BytesIO(z.read(f"EWELD/Weather Data/W{k}.csv")), parse_dates=["Time"]).set_index("Time")["Temperature(F)"]
    c = (w - 32) * 5 / 9; c = c[~c.index.duplicated()]
    g = c.groupby(c.index.normalize()); d = g.mean(); d[g.count() < 48] = np.nan  # 15 phút: 48 mẫu = 12 giờ
    return d.reindex(pd.date_range("2016-01-01", "2022-12-31")).interpolate(limit=3, limit_area="inside")


def _job(a):
    i, uid, E, T = a
    rows = U.fit_direction(uid, E, T, 2018, 2019, 31000000 + i, periods=(12,)) + U.fit_direction(uid, E, T, 2019, 2018, 31500000 + i, periods=(12,))
    for r in rows: r["direction"] = "forward" if r["base_year"] == 2018 else "reverse"
    return rows


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); z = zipfile.ZipFile(Z)
    l2 = pd.read_csv(U.ROOT / "D0" / "scan_eweld_l2.csv"); keep = l2[l2.L2_2018 & l2.L2_2019]; city = keep.set_index("user").city.to_dict()
    temps = {f"CT{k}": city_temp(z, k) for k in (1, 2, 3)}; jobs = []
    for i, n in enumerate(sorted(x for x in z.namelist() if x.startswith("EWELD/Electricity Consumption/") and x.endswith(".csv"))):
        uid = n.split("/")[-1][:-4]
        if uid not in city: continue
        s = pd.read_csv(io.BytesIO(z.read(n)), parse_dates=["Time"]).set_index("Time")["Value"].astype(float)
        h = S.hourly_from_15min(s).reindex(pd.date_range("2016-01-01", "2022-12-31 23:00", freq="h"))
        v = h.mask(U.flat_run_mask(h.values, 24) | (h.values == 0) | (h.values < 0)); v = U.interp_short(v, 2); d = U.daily_energy(v)
        jobs.append((i, uid, d, temps[city[uid]].reindex(d.index)))
    with Pool(8) as p: res = p.map(_job, jobs, chunksize=2)
    x = pd.DataFrame([r for rr in res for r in rr]); x = x[x.method.isin(["ASH", "NW", "BAY"])].copy()
    x["city"] = x.building_id.map(city); x["section"] = x.building_id.map(keep.set_index("user").section.to_dict())
    x.to_csv(OUT / "eweld_intervals.csv.gz", index=False, float_format="%.6g")
    QB = pd.read_csv(U.ROOT / "prereg" / "QHAT_FIXED_N01.csv"); QB = QB[(QB.screen == "K0") & (QB.period_m == 12)]
    x["c"] = (x.lower + x.upper) / 2; x["h"] = (x.upper - x.lower) / 2; x["score"] = x.c.abs() / x.h; rows = []
    for (m, dr), g in x.groupby(["method", "direction"]):
        q = float(QB[(QB.method == m) & (QB.direction == dr)].qhat_S1.iloc[0]); n = len(g); k = int(g.contains0.sum()); kc = int((g.score <= q).sum())
        lo, hi = U.wilson(k, n); clo, chi = U.wilson(kc, n)
        rows.append(dict(label="descriptive, single city", method=m, direction=dr, n=n, n_city_CT2=int((g.city == "CT2").sum()), coverage=k / n, wilson_lo=lo, wilson_hi=hi,
                         qhat_bdg2=q, coverage_cal_bdg2=kc / n, cal_wilson_lo=clo, cal_wilson_hi=chi, qhat_needed=U.conformal_q(g.score.values, 0.95),
                         z_abs_median=g.z_norm.abs().median()))
    r = pd.DataFrame(rows); r.to_csv(OUT / "eweld_coverage.csv", index=False, float_format="%.5f"); print(r.round(3).to_string())
