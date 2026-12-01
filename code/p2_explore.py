"""N01 P2 Việc 2 — chốt phần khám phá (9 site kham_pha, raw × L2). KHÁM PHÁ.
python p2_explore.py screen   → P2/explore_screen.csv + prereg/QHAT_FIXED_N01.csv  (dùng cache P1 _data/N01/p1_intervals_raw_L2.csv)
python p2_explore.py l2prime  → _data/N01/p2_daily_raw_L2p_khampha.parquet, _data/N01/p2_intervals_raw_L2p_khampha.csv, P2/explore_l2prime.csv
Luật sàng (ghi vào prereg): theo từng chiều, toà bị bỏ nếu |Ŝ_ASH,12th| / Ê_12th > ngưỡng (K50: 0,5; K30: 0,3); bỏ cho mọi phương pháp và mọi kỳ của chiều đó.
"""
import sys, json, time, numpy as np, pandas as pd
from multiprocessing import Pool
import p1_common as U

LEVELS = {"K0": None, "K50": 0.50, "K30": 0.30}
METHODS = ["ASH", "NW", "BAY"]


def screen_ids(x, thr):
    """x: khoảng của một chiều (mọi kỳ/phương pháp). Trả tập toà bị bỏ."""
    if thr is None: return set()
    a = x[(x.method == "ASH") & (x.period_m == 12)]
    return set(a[(a.savings.abs() / a.E_pred) > thr].building_id)


def summarize_level(x, level, thr, tag):
    rows, qrows = [], []
    for dr in ("forward", "reverse"):
        xd = x[x.direction == dr]; drop = screen_ids(xd, thr); kept = xd[~xd.building_id.isin(drop)]
        dsite = pd.Series(sorted(drop)).map(U.site_of).value_counts().to_dict() if drop else {}
        for per in (3, 6, 12):
            for m in METHODS + ["OLS_ref"]:
                g = kept[(kept.period_m == per) & (kept.method == m)]
                c = (g.lower + g.upper) / 2; h = (g.upper - g.lower) / 2
                q = U.conformal_q((c.abs() / h).values, 0.95)
                k = int(g.contains0.sum()); n = len(g); lo, hi = U.wilson(k, n)
                s = g.savings / g.E_actual * 100
                rows.append(dict(data=tag, screen=level, threshold=thr, direction=dr, period_m=per, method=m, n=n, n_dropped=len(drop),
                                 dropped_by_site=json.dumps(dsite), coverage=k / n, wilson_lo=lo, wilson_hi=hi, false_claim=g.claim.mean(),
                                 qhat_S1=q, minclaim_median_pct=float(np.median(q * h / g.E_actual * 100)),
                                 common_shift_median_pct=float(s.median()), common_shift_kwh_pct=float(g.savings.sum() / g.E_actual.sum() * 100)))
                if m in METHODS:
                    qrows.append(dict(screen=level, threshold=thr, direction=dr, period_m=per, method=m, n_explore=n, qhat_S1=q,
                                      rule="q = phần tử thứ ceil((n+1)*0,95) của |c|/h, toàn bộ toà khám phá raw×L2 sau sàng; không LOSO"))
    return rows, qrows


def screen():
    x = pd.read_csv(U.D / "p1_intervals_raw_L2.csv"); U.assert_kham_pha(x.building_id.unique())
    rows, qrows = [], []
    for lv, thr in LEVELS.items():
        r, q = summarize_level(x, lv, thr, "raw_L2"); rows += r; qrows += q
    s = pd.DataFrame(rows); U.write_csv(s, U.P2 / "explore_screen.csv", float_format="%.5f")
    pd.DataFrame(qrows).to_csv(U.ROOT / "prereg" / "QHAT_FIXED_N01.csv", index=False, float_format="%.6f")
    t = s[(s.period_m == 12) & s.method.isin(METHODS)]
    print(t[["screen", "direction", "method", "n", "n_dropped", "coverage", "qhat_S1", "minclaim_median_pct", "common_shift_median_pct", "common_shift_kwh_pct"]].round(3).to_string())
    print(t.drop_duplicates(["screen", "direction"])[["screen", "direction", "dropped_by_site"]].to_string())


def keep_L2p(d):
    for yr in (2016, 2017):
        dy = d.loc[f"{yr}-01-01":f"{yr}-12-31"]
        if dy.notna().mean() < 0.85: return False
        if (dy.notna().groupby(dy.index.month).sum() < 20).sum() > 1: return False
    return True


def _job(a):
    idx, b, E, T = a
    off = idx + 17000000
    rows = U.fit_direction(b, E, T, 2016, 2017, off) + U.fit_direction(b, E, T, 2017, 2016, off + 500000)
    for r in rows: r.update(version="raw", rule="L2p", direction="forward" if r["base_year"] == 2016 else "reverse")
    return rows


def l2prime():
    mf = pd.read_csv(U.BDG / "missing.csv", index_col=0).iloc[:, 0]
    ids = sorted(b for b in mf.index if U.site_of(b) in U.KHAM_PHA and mf[b] <= 0.05)
    h = pd.read_parquet(U.D / "bdg2_raw" / "raw_khampha.parquet"); h = h[[c for c in ids if c in h.columns]]
    U.assert_kham_pha(h.columns)
    with open(U.D / "p1_read_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(time=time.strftime("%Y-%m-%dT%H:%M:%S"), what="p2_l2prime_raw_khampha", n_cols=h.shape[1], sites=sorted({U.site_of(c) for c in h.columns}))) + "\n")
    daily, status = {}, {}
    for b in h.columns:
        v = h[b].astype(float); m = U.flat_run_mask(v.values, 24) | (v.values == 0) | (v.values < 0)
        d = U.daily_energy(v.mask(m))
        if keep_L2p(d): daily[b] = d; status[b] = "kept"
        else: status[b] = "valid_days"
    dd = pd.DataFrame(daily); dd.to_parquet(U.D / "p2_daily_raw_L2p_khampha.parquet")
    wd = pd.read_parquet(U.D / "weather_daily.parquet")
    jobs = [(i, b, dd[b], wd[U.site_of(b)].reindex(dd.index)) for i, b in enumerate(sorted(dd.columns))]
    with Pool(8) as p: res = p.map(_job, jobs, chunksize=4)
    x = pd.DataFrame([r for rr in res for r in rr]); x.to_csv(U.D / "p2_intervals_raw_L2p_khampha.csv", index=False, float_format="%.6g")
    rows, _ = summarize_level(x, "K0", None, "raw_L2p")
    s = pd.DataFrame(rows)
    cnt = pd.Series(status).rename("status").to_frame(); cnt["site_id"] = cnt.index.map(U.site_of)
    c = cnt.groupby("site_id").status.value_counts().unstack(fill_value=0).reset_index()
    U.write_csv(s, U.P2 / "explore_l2prime.csv", float_format="%.5f"); U.write_csv(c, U.P2 / "explore_l2prime_counts.csv")
    print(c.to_string()); print(s[(s.period_m == 12) & s.method.isin(METHODS)][["direction", "method", "n", "coverage", "qhat_S1"]].round(3).to_string())


if __name__ == "__main__":
    U.P2 = U.ROOT / "P2"
    {"screen": screen, "l2prime": l2prime}[sys.argv[1]]()
