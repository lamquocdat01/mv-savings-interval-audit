"""N01 P2 Việc 4 — chạy XÁC NHẬN trên site giữ kín Bull/Lamb/Gator theo prereg/PREREG_N01.md (sha256 fc357d34…).
python p2_holdout.py prep     → _data/N01/p2_hold_daily_{variant}.parquet, P2/filter_counts.csv (kiểm ngưỡng dừng)
python p2_holdout.py fit      → _data/N01/p2_hold_intervals_{variant}.csv (cache)
python p2_holdout.py analyze  → P2/intervals_holdout.csv, coverage_holdout.csv, h_tests.csv, sub_*.csv
Biến thể: main (raw×L2), L1, L2p, cleanedL2, gap1, gap5, gap10.
"""
import sys, json, time, numpy as np, pandas as pd, statsmodels.api as sm
from multiprocessing import Pool
import p1_common as U

P2 = U.ROOT / "P2"; PRE = U.ROOT / "prereg"
HOLD_SITES = ["Bull", "Lamb", "Gator"]
METHODS = ["ASH", "NW", "BAY"]
SEED_OFF = {"main": 23000000, "L1": 31000000, "L2p": 37000000, "cleanedL2": 41000000, "gap1": 43000000, "gap5": 47000000, "gap10": 53000000}
GAPS = {"gap1": 0.01, "gap5": 0.05, "gap10": 0.10}
LOG = U.D / "p1_read_log.jsonl"


def log_read(what, cols):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(time=time.strftime("%Y-%m-%dT%H:%M:%S"), what=what, n_cols=len(cols), sites=sorted({U.site_of(c) for c in cols})), ensure_ascii=False) + "\n")


def candidates():
    mf = pd.read_csv(U.BDG / "missing.csv", index_col=0).iloc[:, 0]
    return sorted(b for b in mf.index if U.site_of(b) in HOLD_SITES and mf[b] <= 0.05)


def keep_L2(d, p=0.90, max_bad_months=0):
    for yr in (2016, 2017):
        dy = d.loc[f"{yr}-01-01":f"{yr}-12-31"]
        if dy.notna().mean() < p: return False
        if (dy.notna().groupby(dy.index.month).sum() < 20).sum() > max_bad_months: return False
    return True


def windows_ok(d, year):
    ok = d.loc[f"{year}-01-01":f"{year}-12-31"].notna().sum() >= 300
    for per in (3, 6, 12):
        end = pd.Timestamp(f"{year}-01-01") + pd.DateOffset(months=per) - pd.Timedelta(days=1)
        ok &= d.loc[f"{year}-01-01":end].notna().mean() >= 0.90
    return ok


def l2_daily(v):
    m = U.flat_run_mask(v.values, 24) | (v.values == 0) | (v.values < 0)
    return U.daily_energy(v.mask(m))


def insert_gaps(v, frac, seed):
    rng = np.random.default_rng(seed); n = len(v); nb = n // 6; k = int(round(frac * n / 6))
    blocks = rng.choice(nb, size=k, replace=False); m = np.zeros(n, bool)
    for b in blocks: m[b * 6:(b + 1) * 6] = True
    return v.mask(m)


def prep():
    ids = candidates()
    hdr = pd.read_csv(U.D / "bdg2_raw" / "electricity_raw.csv", nrows=0).columns
    use = ["timestamp"] + [c for c in hdr if c in ids]
    raw = pd.read_csv(U.D / "bdg2_raw" / "electricity_raw.csv", usecols=use, parse_dates=["timestamp"]).set_index("timestamp")
    raw = raw.groupby(level=0).mean().reindex(pd.date_range("2016-01-01", "2017-12-31 23:00", freq="h")).astype(float)
    log_read("p2_holdout_raw_usecols", list(raw.columns))
    cl = pd.read_parquet(U.D / "elec_hourly.parquet", columns=[c for c in ids]).astype(float)
    log_read("p2_holdout_cleaned_columns", list(cl.columns))
    out = {k: {} for k in ["main", "L1", "L2p", "cleanedL2", "gap1", "gap5", "gap10"]}; rows = []
    for i, b in enumerate(ids):
        r = dict(building_id=b, site_id=U.site_of(b), in_raw=b in raw.columns)
        if b in raw.columns:
            v = raw[b]; d2 = l2_daily(v)
            r["main"] = "kept" if keep_L2(d2) else "valid_days"
            if r["main"] == "kept": out["main"][b] = d2
            r["L1"] = "flat>168h" if U.max_flat_run(v.values) > 168 else ("kept" if (lambda d: windows_ok(d, 2016) and windows_ok(d, 2017))(U.daily_energy(v)) else "valid_days")
            if r["L1"] == "kept": out["L1"][b] = U.daily_energy(v)
            r["L2p"] = "kept" if keep_L2(d2, 0.85, 1) else "valid_days"
            if r["L2p"] == "kept": out["L2p"][b] = d2
            if r["main"] == "kept":
                for g, fr in GAPS.items():
                    dg = l2_daily(insert_gaps(v, fr, 20261203 + i + int(fr * 100) * 1000))
                    r[g] = "kept" if keep_L2(dg) else "valid_days"
                    if r[g] == "kept": out[g][b] = dg
        if b in cl.columns:
            dc = l2_daily(cl[b]); r["cleanedL2"] = "kept" if keep_L2(dc) else "valid_days"
            if r["cleanedL2"] == "kept": out["cleanedL2"][b] = dc
        rows.append(r)
    for k, dct in out.items(): pd.DataFrame(dct).to_parquet(U.D / f"p2_hold_daily_{k}.parquet")
    st = pd.DataFrame(rows); st.to_csv(P2 / "filter_status_by_building.csv", index=False)
    cnt = []
    for var in ["main", "L1", "L2p", "cleanedL2", "gap1", "gap5", "gap10"]:
        for site in HOLD_SITES + ["ALL"]:
            g = st if site == "ALL" else st[st.site_id == site]
            vc = g[var].value_counts(dropna=False).to_dict() if var in g else {}
            cnt.append(dict(variant=var, site_id=site, n_candidates=len(g), n_in_file=int(g.in_raw.sum()),
                            **{f"n_{str(k)}": int(v) for k, v in vc.items()}))
    c = pd.DataFrame(cnt).fillna(0); c.to_csv(P2 / "filter_counts.csv", index=False)
    print(c.to_string())
    n_main = len(out["main"]); print("Sau L2 (chính):", n_main, "toà →", "STOP (< 60)" if n_main < 60 else "đi tiếp")


def _job(a):
    idx, b, E, T, var = a; off = idx + SEED_OFF[var]
    per = (3, 6, 12) if var in ("main",) else (12,)
    rows = U.fit_direction(b, E, T, 2016, 2017, off, periods=per) + U.fit_direction(b, E, T, 2017, 2016, off + 500000, periods=per)
    for r in rows: r.update(variant=var, direction="forward" if r["base_year"] == 2016 else "reverse",
                            usage=U.META.primaryspaceusage.get(b, "Other"))
    return rows


def fit():
    wd = pd.read_parquet(U.D / "weather_daily.parquet")
    for var in SEED_OFF:
        d = pd.read_parquet(U.D / f"p2_hold_daily_{var}.parquet")
        if d.shape[1] == 0: print(var, "0 toà"); continue
        jobs = [(i, b, d[b], wd[U.site_of(b)].reindex(d.index), var) for i, b in enumerate(sorted(d.columns))]
        with Pool(8) as p: res = p.map(_job, jobs, chunksize=2)
        x = pd.DataFrame([r for rr in res for r in rr]); x.to_csv(U.D / f"p2_hold_intervals_{var}.csv", index=False, float_format="%.6g")
        print(var, x.building_id.nunique(), "toà", len(x), "dòng")


# ---------------- phân tích ----------------
QH = None


def qhat(screen, dr, per, m):
    t = QH[(QH.screen == screen) & (QH.direction == dr) & (QH.period_m == per) & (QH.method == m)]
    return float(t.qhat_S1.iloc[0])


def add_cal(g, screen="K0"):
    g = g.copy(); g["c"] = (g.lower + g.upper) / 2; g["h"] = (g.upper - g.lower) / 2
    g["qhat"] = [qhat(screen, r.direction, r.period_m, r.method) for r in g.itertuples()]
    g["covered_cal"] = g.c.abs() <= g.qhat * g.h
    g["minclaim_pct"] = g.qhat * g.h / g.E_actual * 100
    g["claim_cal"] = (g.c - g.qhat * g.h) > 0
    return g


def boot_ci(vals, stat, B=2000, seed=20261202):
    v = np.asarray(vals); rng = np.random.default_rng(seed); n = len(v)
    bs = [stat(v[rng.integers(0, n, n)]) for _ in range(B)]
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def cov_rows(x, keys, tag):
    rows = []
    for k, g in x.groupby(keys):
        n = len(g); kc = int(g.contains0.sum()); lo, hi = U.wilson(kc, n); blo, bhi = boot_ci(g.contains0.values.astype(float), np.mean)
        kk = int(g.covered_cal.sum()); clo, chi = U.wilson(kk, n)
        mlo, mhi = boot_ci(g.minclaim_pct.values, np.median)
        rows.append(dict(**dict(zip(keys, k if isinstance(k, tuple) else (k,))), set=tag, n=n, coverage=kc / n, wilson_lo=lo, wilson_hi=hi,
                         boot_lo=blo, boot_hi=bhi, false_claim=g.claim.mean(), fc_wilson_lo=U.wilson(int(g.claim.sum()), n)[0],
                         fc_wilson_hi=U.wilson(int(g.claim.sum()), n)[1], miss_upper_lt0=(g.upper < 0).mean(),
                         coverage_cal=kk / n, cal_wilson_lo=clo, cal_wilson_hi=chi, minclaim_median_pct=float(g.minclaim_pct.median()),
                         minclaim_boot_lo=mlo, minclaim_boot_hi=mhi, width_median_pct=float(g.width_pct.median()),
                         placebo_savings_median_pct=float((g.savings / g.E_actual * 100).median()),
                         common_shift_kwh_pct=float(g.savings.sum() / g.E_actual.sum() * 100)))
    return rows


def analyze():
    global QH
    QH = pd.read_csv(PRE / "QHAT_FIXED_N01.csv")
    x = pd.read_csv(U.D / "p2_hold_intervals_main.csv"); x = add_cal(x[x.method.isin(METHODS + ["OLS_ref"])].pipe(lambda d: d[d.method.isin(METHODS)]))
    x.to_csv(P2 / "intervals_holdout.csv", index=False, float_format="%.6g")
    rows = cov_rows(x, ["direction", "period_m", "method"], "holdout_pooled") + cov_rows(x, ["direction", "period_m", "method", "site_id"], "holdout_site")
    xo = pd.read_csv(U.D / "p2_hold_intervals_main.csv"); xo = xo[xo.method == "OLS_ref"]
    for (dr, per), g in xo.groupby(["direction", "period_m"]):
        n = len(g); k = int(g.contains0.sum()); lo, hi = U.wilson(k, n)
        rows.append(dict(direction=dr, period_m=per, method="OLS_ref", set="holdout_pooled", n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi, false_claim=g.claim.mean()))
    cov = pd.DataFrame(rows); cov.to_csv(P2 / "coverage_holdout.csv", index=False, float_format="%.5f")
    # ---- H1–H3b ----
    H = []
    p12 = cov[(cov.set == "holdout_pooled") & (cov.period_m == 12) & cov.method.isin(METHODS)]
    for r in p12.itertuples():
        H.append(dict(hyp="H1", method=r.method, direction=r.direction, stat="wilson_hi", value=r.wilson_hi, coverage=r.coverage, pass_=r.wilson_hi < 0.70))
    for (dr, m), g in x[x.period_m == 12].groupby(["direction", "method"]):
        z = lambda v: (v - v.mean()) / v.std(ddof=0)
        X = sm.add_constant(pd.DataFrame({"cv": z(g.cv_rmse_pct), "rho": z(g.rho_hat), "logn": z(np.log(g.n_base))}).fillna(0))
        res = sm.Logit(g.contains0.astype(float).values, X).fit(disp=0); ci = res.conf_int()
        H.append(dict(hyp="H2", method=m, direction=dr, stat="coef_cv", value=res.params["cv"], ci_lo=ci.loc["cv", 0], ci_hi=ci.loc["cv", 1],
                      pass_=bool(res.params["cv"] > 0 and ci.loc["cv", 0] > 0), primary=(m == "ASH" and dr == "forward")))
    for r in p12.itertuples():
        H.append(dict(hyp="H3", method=r.method, direction=r.direction, stat="coverage_cal", value=r.coverage_cal, ci_lo=r.cal_wilson_lo, ci_hi=r.cal_wilson_hi,
                      pass_=0.90 <= r.coverage_cal <= 0.98, primary=r.method == "ASH"))
        H.append(dict(hyp="H3b", method=r.method, direction=r.direction, stat="minclaim_median_pct", value=r.minclaim_median_pct, ci_lo=r.minclaim_boot_lo,
                      ci_hi=r.minclaim_boot_hi, pass_=r.minclaim_median_pct >= 15, primary=r.method == "ASH"))
    Hd = pd.DataFrame(H); Hd.to_csv(P2 / "h_tests.csv", index=False, float_format="%.5f")
    # ---- phân tích phụ ----
    sub = []
    for var in ["L1", "L2p", "cleanedL2", "gap1", "gap5", "gap10"]:
        f = U.D / f"p2_hold_intervals_{var}.csv"
        if not f.exists(): continue
        y = pd.read_csv(f); y = add_cal(y[y.method.isin(METHODS)])
        for r in cov_rows(y, ["direction", "period_m", "method"], var): sub.append(r)
    # sàng K50/K30 (trên bản chính)
    for lv, thr in (("K50", 0.5), ("K30", 0.3)):
        keep = []
        for dr in ("forward", "reverse"):
            a = x[(x.direction == dr) & (x.method == "ASH") & (x.period_m == 12)]
            drop = set(a[(a.savings.abs() / a.E_pred) > thr].building_id)
            keep.append(x[(x.direction == dr) & ~x.building_id.isin(drop)])
        y = add_cal(pd.concat(keep).drop(columns=["c", "h", "qhat", "covered_cal", "minclaim_pct", "claim_cal"]), screen=lv)
        for r in cov_rows(y[y.period_m == 12], ["direction", "period_m", "method"], lv):
            r["n_dropped"] = int(x[(x.direction == r["direction"]) & (x.method == "ASH") & (x.period_m == 12)].building_id.nunique() - r["n"]); sub.append(r)
    pd.DataFrame(sub).to_csv(P2 / "sub_sensitivity.csv", index=False, float_format="%.5f")
    # cấy savings
    imp = []
    for m, g in x[(x.direction == "forward") & (x.period_m == 12)].groupby("method"):
        for f in (0.05, 0.10, 0.20):
            sh = f * g.E_actual
            imp.append(dict(method=m, implant_frac=f, n=len(g), claim_rate_raw=float((g.lower + sh > 0).mean()), claim_rate_cal=float((g.c - g.qhat * g.h + sh > 0).mean()),
                            placebo_claim_raw=float(g.claim.mean()), placebo_claim_cal=float(g.claim_cal.mean())))
    pd.DataFrame(imp).to_csv(P2 / "sub_implant.csv", index=False, float_format="%.5f")
    # danh mục cùng site
    prt = []
    for (dr, m), g in x[x.period_m == 12].groupby(["direction", "method"]):
        q = qhat("K0", dr, 12, m)
        for N in (5, 20, 50):
            rng = np.random.default_rng(20261204 + N); cov_i = cov_ii = tot = 0; halves_i, halves_ii = [], []; used = []
            for site, gs in g.groupby("site_id"):
                if len(gs) < N: continue
                used.append(site); idx = np.array([rng.choice(len(gs), N, replace=False) for _ in range(2000)])
                c = gs.c.values[idx].sum(1); E = gs.E_actual.values[idx].sum(1); hi_ = 1.959964 * np.sqrt(((gs.h.values / gs.q.values)[idx] ** 2).sum(1))
                cov_i += int((np.abs(c) <= hi_).sum()); cov_ii += int((np.abs(c) <= q * hi_).sum()); tot += len(c)
                halves_i.append(hi_ / E * 100); halves_ii.append(q * hi_ / E * 100)
            if tot == 0: continue
            prt.append(dict(direction=dr, method=m, N=N, sites_used=";".join(used), n_portfolios=tot, coverage_i=cov_i / tot, coverage_ii=cov_ii / tot,
                            half_median_i_pct=float(np.median(np.concatenate(halves_i))), half_median_ii_pct=float(np.median(np.concatenate(halves_ii)))))
    pd.DataFrame(prt).to_csv(P2 / "sub_portfolio.csv", index=False, float_format="%.5f")
    # theo loại toà
    u = x[x.period_m == 12].copy(); vc = u.drop_duplicates("building_id").usage.value_counts()
    u["usage_grp"] = u.usage.where(u.usage.isin(vc[vc >= 10].index), "Other")
    pd.DataFrame(cov_rows(u, ["direction", "method", "usage_grp"], "usage")).to_csv(P2 / "sub_usage.csv", index=False, float_format="%.5f")
    print(Hd.to_string())


if __name__ == "__main__":
    {"prep": prep, "fit": fit, "analyze": analyze}[sys.argv[1]]()
