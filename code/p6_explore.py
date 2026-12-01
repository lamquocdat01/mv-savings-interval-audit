"""N01 P6 Việc 2 — khám phá GoiEner, CHỈ tỉnh khám phá (đọc daily_L2_kham_pha.parquet; không đọc file giữ kín).
Mô hình chính và ba khoảng qua p1_common.fit_direction (không chỉnh tham số). Cặp 2018–19 (chính) và 2015–16, 2016–17, 2017–18; hai chiều; 12 tháng.
Ghi R1/explore/explore_intervals.csv.gz, explore_summary.csv; R1/QHAT_FIXED_GOIENER.csv (q̂ = phần tử thứ ⌈(n+1)·0,95⌉ của |c|/h, như QHAT_FIXED_N01)."""
import time, numpy as np, pandas as pd
from multiprocessing import Pool
import p1_common as U
import p6_common as G

OUT = G.R1 / "explore"; PAIRS = [(2018, 2019), (2015, 2016), (2016, 2017), (2017, 2018)]


def _job(a):
    user, pop, prov, E, T, pairs = a; rows = []
    for (y0, y1) in pairs:
        for by, ry, dr in ((y0, y1, "forward"), (y1, y0, "reverse")):
            try:
                r = U.fit_direction(user, E, T, by, ry, G.seed_of(user) + (0 if dr == "forward" else 500000), periods=(12,), use_bay=(pop == "NR" or G.bay_sub(user)))
            except Exception as e:
                r = [dict(building_id=user, base_year=by, rep_year=ry, error=str(e)[:80])]
            for x in r: x.update(population=pop, province=prov, pair=f"{y0}-{y1}", direction=dr)
            rows += r
    return rows


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); t0 = time.time()
    t = G.table(); t = t[t.role == "kham_pha"].reset_index(drop=True)
    d = pd.read_parquet(G.GD / "daily_L2_kham_pha.parquet"); temp = pd.read_parquet(G.TEMP)
    el = {p: G.eligible(t, list(p)) for p in PAIRS}
    jobs = []
    for i, r in t.iterrows():
        if r.population not in ("NR", "HH"): continue
        pairs = [p for p in PAIRS if el[p][i]]
        if pairs: jobs.append((r.user, r.population, r.province, d[r.user].astype(float), temp[r.province].reindex(d.index), pairs))
    print("điểm khám phá có ít nhất một cặp:", len(jobs), {f"{p}": int(el[p][(t.population == 'NR').values].sum()) for p in PAIRS}, flush=True)
    with Pool(8) as pool: res = pool.map(_job, jobs, chunksize=4)
    x = pd.DataFrame([r for rr in res for r in rr]); x.to_csv(OUT / "explore_intervals.csv.gz", index=False, float_format="%.6g")
    ok = G.add_score(x[x.method.isin(G.METHODS)])
    rows, qrows = [], []
    for (pop, pair, m, dr), g in ok.groupby(["population", "pair", "method", "direction"]):
        k = int(g.contains0.sum()); n = len(g); lo, hi = U.wilson(k, n); q = U.conformal_q(g.score.values, G.LEV); blo, bhi = G.cluster_boot_q(g)
        mc = q * g.h / g.E_actual * 100
        rows.append(dict(population=pop, pair=pair, method=m, direction=dr, n=n, n_provinces=g.province.nunique(), coverage=k / n, wilson_lo=lo, wilson_hi=hi,
                         z_abs_median=g.z_norm.abs().median(), qhat=q, qhat_clusterboot_lo=blo, qhat_clusterboot_hi=bhi,
                         minclaim_median_pct=mc.median(), minclaim_q25_pct=mc.quantile(.25), minclaim_q75_pct=mc.quantile(.75), cv_median_pct=g.cv_rmse_pct.median()))
        qrows.append(dict(population=pop, pair=pair, direction=dr, period_m=12, method=m, n_explore=n, qhat=q, qhat_clusterboot_lo=blo, qhat_clusterboot_hi=bhi,
                          rule="q = phần tử thứ ceil((n+1)*0,95) của |c|/h, toàn bộ điểm khám phá đủ điều kiện; không LOSO"))
    s = pd.DataFrame(rows); s.to_csv(OUT / "explore_summary.csv", index=False, float_format="%.5f")
    pd.DataFrame(qrows).to_csv(G.R1 / "QHAT_FIXED_GOIENER.csv", index=False, float_format="%.6f")
    print(s[s.pair == "2018-2019"][["population", "method", "direction", "n", "coverage", "wilson_hi", "z_abs_median", "qhat", "qhat_clusterboot_lo", "qhat_clusterboot_hi", "minclaim_median_pct"]].round(3).to_string())
    print(s[s.pair != "2018-2019"].pivot_table(index=["population", "pair"], columns=["method", "direction"], values="coverage").round(3).to_string())
    print("lỗi:", int(x.get("error", pd.Series(dtype=object)).notna().sum()), "| giây:", round(time.time() - t0))
