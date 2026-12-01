"""N01 P3c — phân tích khám phá sau phản biện R2 (exploratory, post-review). CHỈ 9 site khám phá BDG2 + nửa khám phá UCI.
Danh sách phép thử ghi trước trong P3/explore_r2/EXPLORE_R2_NOTE.md (sha256 ở EXPLORE_R2_NOTE_prerun.sha256).
python p3c_explore.py t1 | t2 | t3 | t4 | t5 | t6 | t7 | t8 | t9 | all
"""
import sys, json, time, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy import stats
import p1_common as U
import s0_core as C

OUT = U.ROOT / "P3" / "explore_r2"
SEED = 20261201; B = 2000; LEV = 0.95
METHODS = ["ASH", "NW", "BAY"]
HDR = "# EXPLORATORY, POST-REVIEW (P3c N01, 01-12-2026) — chỉ 9 site khám phá BDG2 / nửa khám phá UCI; không phải kết quả xác nhận\n"


def wcsv(df, name):
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        f.write(HDR); df.to_csv(f, index=False, float_format="%.5f")
    print("→", name, len(df), "dòng")


def logread(what, cols):
    with open(OUT / "read_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), what=what, n=len(cols), sites=sorted({U.site_of(c) for c in cols})), ensure_ascii=False) + "\n")


def intervals():
    x = pd.read_csv(U.D / "p1_intervals_raw_L2.csv")
    U.assert_kham_pha(list(x.building_id.unique())); logread("p1_intervals_raw_L2", list(x.building_id.unique()))
    x = x[x.method.isin(METHODS)].copy()
    x["c"] = (x.lower + x.upper) / 2; x["h"] = (x.upper - x.lower) / 2; x["score"] = x.c.abs() / x.h
    return x


def wil(k, n):
    lo, hi = U.wilson(k, n); return lo, hi


# ---------------- 1. LOSO ----------------
def t1():
    x = intervals(); x = x[x.period_m == 12]; rows = []
    for (m, dr), g in x.groupby(["method", "direction"]):
        K = N = Kc = 0; mc = []
        for s in U.KHAM_PHA:
            tr, te = g[g.site_id != s], g[g.site_id == s]
            if len(te) == 0: continue
            q = U.conformal_q(tr.score.values, LEV); kc = int((te.score <= q).sum()); k = int(te.contains0.sum()); n = len(te)
            lo, hi = wil(kc, n); mcl = (q * te.h / te.E_actual * 100)
            rows.append(dict(method=m, direction=dr, site_id=s, n=n, qhat_train=q, coverage_nominal=k / n, coverage_cal=kc / n, cal_wilson_lo=lo, cal_wilson_hi=hi,
                             minclaim_median_pct=mcl.median(), minclaim_q25_pct=mcl.quantile(.25), minclaim_q75_pct=mcl.quantile(.75)))
            K += k; N += n; Kc += kc; mc += list(mcl)
        lo, hi = wil(Kc, N); sub = pd.DataFrame([r for r in rows if r["method"] == m and r["direction"] == dr])
        rows.append(dict(method=m, direction=dr, site_id="POOLED", n=N, qhat_train=np.nan, coverage_nominal=K / N, coverage_cal=Kc / N, cal_wilson_lo=lo, cal_wilson_hi=hi,
                         minclaim_median_pct=np.median(mc), minclaim_q25_pct=np.quantile(mc, .25), minclaim_q75_pct=np.quantile(mc, .75),
                         site_cov_cal_min=sub.coverage_cal.min(), site_cov_cal_max=sub.coverage_cal.max(),
                         n_sites_cal_below90=int((sub.coverage_cal < 0.90).sum()), n_sites=len(sub)))
    wcsv(pd.DataFrame(rows), "loso.csv")


# ---------------- 2. cluster bootstrap q̂ ----------------
def t2():
    x = intervals(); x = x[x.period_m == 12]; rows = []; rng = np.random.default_rng(SEED)
    for (m, dr), g in x.groupby(["method", "direction"]):
        by = {s: g[g.site_id == s].score.values for s in U.KHAM_PHA if (g.site_id == s).any()}; sites = list(by)
        qs = np.array([U.conformal_q(np.concatenate([by[s] for s in rng.choice(sites, len(sites), replace=True)]), LEV) for _ in range(B)])
        q0 = U.conformal_q(g.score.values, LEV)
        rows.append(dict(method=m, direction=dr, level="pooled", site_id="ALL", n=len(g), qhat=q0, boot_lo=np.percentile(qs, 2.5), boot_hi=np.percentile(qs, 97.5),
                         boot_median=np.median(qs)))
        for s in sites:
            rows.append(dict(method=m, direction=dr, level="site", site_id=s, n=len(by[s]), qhat=U.conformal_q(by[s], LEV), boot_lo=np.nan, boot_hi=np.nan, boot_median=np.nan))
    wcsv(pd.DataFrame(rows), "qhat_cluster.csv")


# ---------------- fit helpers (3, 4) ----------------
def daily_weather():
    d = pd.read_parquet(U.D / "p1_daily_raw_L2.parquet"); U.assert_kham_pha(list(d.columns)); logread("p1_daily_raw_L2", list(d.columns))
    wd = pd.read_parquet(U.D / "weather_daily.parquet")
    return d, wd


def base_fit(df, b0, b1):
    base = df.loc[b0:b1].dropna()
    y, Tb, dow = base.E.values.astype(float), base["T"].values.astype(float), base.index.dayofweek.values
    n = len(y); Ebar = y.mean(); sel = C.select_model(Tb, dow, y, True); s, th, tc = sel["struct"], sel["th"], sel["tc"]
    X = C.design(Tb, dow, s, th, tc); b, r, sse = C.ols(X, y); p, nf = sel["p"], X.shape[1]
    return dict(y=y, Tb=Tb, dow=dow, n=n, Ebar=Ebar, s=s, th=th, tc=tc, X=X, b=b, r=r, p=p, nf=nf, sigma=np.sqrt(sse / (n - p)), rho=C.acf1(r))


def rep_obs(df, F, r0, r1):
    ob = df.loc[r0:r1].dropna(); To, do, Eo = ob["T"].values.astype(float), ob.index.dayofweek.values, ob.E.values.astype(float)
    Xo = C.design(To, do, F["s"], F["th"], F["tc"]); Ehat = float((Xo @ F["b"]).sum()); Eact = Eo.sum()
    return To, do, Xo, Ehat, Eact, len(Eo)


LAGS = (4, 10, 30, 90, 180)


def _job3(a):
    bid, E, T = a; df = pd.DataFrame({"E": E, "T": T}); rows = []
    for by, ry, dr in ((2016, 2017, "forward"), (2017, 2016, "reverse")):
        F = base_fit(df, f"{by}-01-01", f"{by}-12-31"); To, do, Xo, Ehat, Eact, m = rep_obs(df, F, f"{ry}-01-01", f"{ry}-12-31"); S = Ehat - Eact
        qn = stats.t.ppf(0.975, F["n"] - F["nf"])
        for L in LAGS:
            hw = qn * np.sqrt(max(C.nw_var_total(F["X"], F["r"], Xo, L), 0))
            rows.append(dict(building_id=bid, site_id=U.site_of(bid), direction=dr, lag=L, savings=S, E_actual=Eact, half=hw, contains0=bool(abs(S) <= hw), width_pct=2 * hw / Eact * 100))
    return rows


def t3():
    d, wd = daily_weather(); jobs = [(b, d[b], wd[U.site_of(b)].reindex(d.index)) for b in sorted(d.columns)]
    with Pool(8) as p: res = p.map(_job3, jobs, chunksize=4)
    raw = pd.DataFrame([r for rr in res for r in rr]); raw.to_csv(OUT / "nw_lags_by_building.csv.gz", index=False, float_format="%.6g")
    rows = []
    for (dr, L), g in raw.groupby(["direction", "lag"]):
        k = int(g.contains0.sum()); n = len(g); lo, hi = wil(k, n)
        rows.append(dict(direction=dr, lag=L, n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi, width_median_pct=g.width_pct.median()))
    wcsv(pd.DataFrame(rows), "nw_lags.csv")


def _job4(a):
    i, bid, E, T = a; df = pd.DataFrame({"E": E, "T": T}); rows = []
    designs = [("within", Y, f"{Y}-01-01", f"{Y}-09-30", f"{Y}-10-01", f"{Y}-12-31") for Y in (2016, 2017)] + \
              [("between_OND", Y, f"{Y}-01-01", f"{Y}-12-31", f"{2033 - Y}-10-01", f"{2033 - Y}-12-31") for Y in (2016, 2017)]
    for j, (kind, Y, b0, b1, r0, r1) in enumerate(designs):
        try:
            F = base_fit(df, b0, b1); To, do, Xo, Ehat, Eact, m = rep_obs(df, F, r0, r1)
        except Exception as e:
            rows.append(dict(building_id=bid, kind=kind, base_year=Y, error=str(e)[:80])); continue
        S = Ehat - Eact; n = F["n"]; br = dict(building_id=bid, site_id=U.site_of(bid), kind=kind, base_year=Y, n_base=n, m_obs=m, E_actual=Eact, savings=S)
        hw, q, _ = C.ashrae_halfwidth(F["sigma"], F["rho"], n, m, Ehat / m, F["Ebar"], F["p"], "t")
        rows.append(dict(br, method="ASH", half=hw, contains0=bool(abs(S) <= hw), z=S / (hw / q)))
        qn = stats.t.ppf(0.975, n - F["nf"]); L = int(np.floor(n ** 0.25))
        hw = qn * np.sqrt(max(C.nw_var_total(F["X"], F["r"], Xo, L), 0))
        rows.append(dict(br, method="NW", half=hw, contains0=bool(abs(S) <= hw), z=S / (hw / qn)))
        try:
            fit = C.bayes_fit(F["Tb"], F["dow"], F["y"] / F["Ebar"], F["s"], F["th"], F["tc"], True)
            rng = np.random.default_rng(SEED + i * 10 + j)
            Sb = C.bayes_totals(fit, To, do, F["s"], U.NSAMP, rng) * F["Ebar"] - Eact; lo, hi = np.percentile(Sb, [2.5, 97.5])
            c = (lo + hi) / 2; h = (hi - lo) / 2
            rows.append(dict(br, method="BAY", half=h, contains0=bool(lo <= 0 <= hi), z=c / (h / 1.959964)))
        except Exception as e:
            rows.append(dict(br, method="BAY", error=str(e)[:80]))
    return rows


def t4():
    d, wd = daily_weather(); jobs = [(i, b, d[b], wd[U.site_of(b)].reindex(d.index)) for i, b in enumerate(sorted(d.columns))]
    with Pool(8) as p: res = p.map(_job4, jobs, chunksize=2)
    raw = pd.DataFrame([r for rr in res for r in rr]); raw.to_csv(OUT / "within_year_by_building.csv.gz", index=False, float_format="%.6g")
    ok = raw[raw.get("error").isna()] if "error" in raw else raw
    rows = []
    for (kind, Y, m), g in ok.groupby(["kind", "base_year", "method"]):
        k = int(g.contains0.sum()); n = len(g); lo, hi = wil(k, n)
        rows.append(dict(design=kind, base_year=Y, method=m, n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi, z_abs_median=g.z.abs().median(),
                         n_errors=int(((raw.kind == kind) & (raw.base_year == Y) & raw.get("error", pd.Series(index=raw.index, dtype=object)).notna() & ((raw.method == m) | raw.method.isna())).sum()) if "error" in raw else 0))
    # tham chiếu (i): 3 tháng giữa hai năm từ P1 (01-01..31-03)
    x = intervals(); x3 = x[x.period_m == 3]
    for (dr, m), g in x3.groupby(["direction", "method"]):
        k = int(g.contains0.sum()); n = len(g); lo, hi = wil(k, n)
        rows.append(dict(design="between_JFM_P1", base_year=2016 if dr == "forward" else 2017, method=m, n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi,
                         z_abs_median=g.z_norm.abs().median(), n_errors=0))
    wcsv(pd.DataFrame(rows), "within_year.csv")


# ---------------- 5. variance decomposition ----------------
def anova_icc(v, grp):
    df = pd.DataFrame(dict(v=v, g=grp)).dropna(); N = len(df); k = df.g.nunique(); ni = df.groupby("g").size().values
    gm = df.v.mean(); means = df.groupby("g").v.mean()
    ssb = (df.groupby("g").size() * (means - gm) ** 2).sum(); ssw = ((df.v - df.g.map(means)) ** 2).sum()
    msb = ssb / (k - 1); msw = ssw / (N - k); n0 = (N - (ni ** 2).sum() / N) / (k - 1)
    s2s = max((msb - msw) / n0, 0.0)
    return dict(n=N, k_sites=k, var_site=s2s, var_building=msw, icc=s2s / (s2s + msw) if (s2s + msw) > 0 else np.nan)


def t5():
    x = intervals(); rows = []
    x["sav_pct"] = x.savings / x.E_actual * 100
    for (m, dr), g in x[x.period_m == 12].groupby(["method", "direction"]):
        for var, v in (("z", g.z_norm), ("z_trim50", g.z_norm.where(g.z_norm.abs() <= 50)), ("savings_pct", g.sav_pct)):
            rows.append(dict(part="anova", method=m, direction=dr, variable=var, **anova_icc(v.values, g.site_id.values)))
    for (m, dr, per), g in x.groupby(["method", "direction", "period_m"]):
        rows.append(dict(part="z_by_period", method=m, direction=dr, variable=f"median_abs_z_{per}m", n=len(g), z_abs_median=g.z_norm.abs().median(), period_m=per))
    wcsv(pd.DataFrame(rows), "var_decomp.csv")


# ---------------- 6. mild screens ----------------
def t6():
    x = intervals(); x = x[x.period_m == 12]; rows = []
    for thr in (0.05, 0.10, 0.15, 0.20):
        for dr in ("forward", "reverse"):
            a = x[(x.direction == dr) & (x.method == "ASH")]; drop = set(a[(a.savings.abs() / a.E_pred) > thr].building_id)
            for m in METHODS:
                g = x[(x.direction == dr) & (x.method == m) & ~x.building_id.isin(drop)]; n = len(g); k = int(g.contains0.sum()); lo, hi = wil(k, n)
                q = U.conformal_q(g.score.values, LEV); mc = q * g.h / g.E_actual * 100
                rows.append(dict(threshold_pct=int(thr * 100), direction=dr, method=m, n_dropped=len(drop), n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi, qhat=q,
                                 minclaim_median_pct=mc.median()))
    wcsv(pd.DataFrame(rows), "screen_mild.csv")


# ---------------- 7. fit strata ----------------
def t7():
    x = intervals(); x = x[x.period_m == 12]; rows = []
    b = x[x.method == "ASH"][["building_id", "direction", "cv_rmse_pct", "nmbe_pct"]]
    for dr, g in b.groupby("direction"):
        for v in ("cv_rmse_pct", "nmbe_pct"):
            q = g[v].quantile([0, .25, .5, .75, 1]).values
            rows.append(dict(part="distribution", direction=dr, variable=v, n=len(g), min=q[0], q25=q[1], median=q[2], q75=q[3], max=q[4]))
    for dr in ("forward", "reverse"):
        bb = b[b.direction == dr].copy(); bb["cv_quartile"] = pd.qcut(bb.cv_rmse_pct, 4, labels=["Q1", "Q2", "Q3", "Q4"])
        bb["g14_monthly"] = (bb.cv_rmse_pct <= 15) & (bb.nmbe_pct.abs() <= 5); bb["g14_hourly"] = (bb.cv_rmse_pct <= 30) & (bb.nmbe_pct.abs() <= 10)
        for m in METHODS:
            g = x[(x.direction == dr) & (x.method == m)].merge(bb[["building_id", "cv_quartile", "g14_monthly", "g14_hourly"]], on="building_id")
            for col, levels in (("cv_quartile", ["Q1", "Q2", "Q3", "Q4"]), ("g14_monthly", [True, False]), ("g14_hourly", [True, False])):
                for lv in levels:
                    s = g[g[col] == lv]; n = len(s)
                    if n == 0: rows.append(dict(part="coverage", direction=dr, method=m, stratum=f"{col}={lv}", n=0)); continue
                    k = int(s.contains0.sum()); lo, hi = wil(k, n)
                    rows.append(dict(part="coverage", direction=dr, method=m, stratum=f"{col}={lv}", n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi,
                                     cv_min=s.cv_rmse_pct.min(), cv_max=s.cv_rmse_pct.max()))
    wcsv(pd.DataFrame(rows), "fit_strata.csv")


# ---------------- 8. UCI pairs ----------------
def t8():
    u = pd.read_csv(U.D / "uci" / "uci_intervals.csv"); u = u[(u.period_m == 12) & (u.method == "ASH")].copy()
    sp = pd.read_csv(U.P1 / "UCI_SPLIT_N01.csv"); kp = set(sp[sp.role == "kham_pha"].iloc[:, 0])
    assert set(u.building_id) <= kp, "uci_intervals chứa khách hàng ngoài nửa khám phá"
    u["score"] = ((u.lower + u.upper) / 2).abs() / ((u.upper - u.lower) / 2); rng = np.random.default_rng(SEED + 8); rows = []
    for (b0, r0), g in u.groupby(["base_year", "rep_year"]):
        s = g.score.values; q = U.conformal_q(s, LEV); bs = np.array([U.conformal_q(rng.choice(s, len(s), replace=True), LEV) for _ in range(B)])
        rows.append(dict(half="exploration", base_year=b0, rep_year=r0, adjacent=abs(r0 - b0) == 1, n=len(s), qhat=q, boot_lo=np.percentile(bs, 2.5), boot_hi=np.percentile(bs, 97.5)))
    h = pd.read_csv(U.ROOT / "P2" / "uci_holdout_yearpairs.csv"); h = h[h.method == "ASH"]
    for r in h.itertuples():
        rows.append(dict(half="held-out (stored, rearranged)", base_year=r.base_year, rep_year=r.rep_year, adjacent=abs(r.rep_year - r.base_year) == 1, n=r.n, qhat=r.qhat_S1,
                         boot_lo=np.nan, boot_hi=np.nan))
    t = pd.DataFrame(rows)
    summ = []
    for half, g in t.groupby("half"):
        for adj, gg in g.groupby("adjacent"):
            summ.append(dict(half=half, base_year=np.nan, rep_year=np.nan, adjacent=adj, n=len(gg), qhat=np.nan, summary="range", qhat_min=gg.qhat.min(), qhat_max=gg.qhat.max(),
                             ratio=gg.qhat.max() / gg.qhat.min()))
    e = t[t.half == "exploration"].set_index(["base_year", "rep_year"]).qhat; hh = t[t.half != "exploration"].set_index(["base_year", "rep_year"]).qhat
    j = pd.concat([e.rename("e"), hh.rename("h")], axis=1).dropna(); rho, pv = stats.spearmanr(j.e, j.h)
    summ.append(dict(half="both", summary="spearman_explore_vs_heldout", n=len(j), rho=rho, p_value=pv))
    wcsv(pd.concat([t.assign(summary="pair"), pd.DataFrame(summ)], ignore_index=True), "uci_pairs.csv")


# ---------------- 9. raw vs cleaned ----------------
def t9():
    ids = sorted(pd.read_parquet(U.D / "p1_daily_raw_L2.parquet").columns); U.assert_kham_pha(ids)
    raw = pd.read_parquet(U.D / "bdg2_raw" / "raw_khampha.parquet")[ids].astype(float)
    cl = pd.read_parquet(U.D / "elec_hourly.parquet", columns=ids).astype(float); logread("raw_vs_cleaned_hourly", ids)
    cl = cl.reindex(raw.index)
    rows = []
    for b in ids:
        out = {}
        for nm, v in (("raw", raw[b]), ("cleaned", cl[b])):
            msk = U.flat_run_mask(v.values, 24) | (v.values == 0) | (v.values < 0); out[nm] = v.mask(msk)
        a, c = out["raw"].values, out["cleaned"].values
        pre = np.isnan(raw[b].values) != np.isnan(cl[b].values)
        pre_val = (~np.isnan(raw[b].values)) & (~np.isnan(cl[b].values)) & (np.abs(raw[b].values - cl[b].values) > 1e-6)
        diff_nan = np.isnan(a) != np.isnan(c); both = ~np.isnan(a) & ~np.isnan(c); diff_val = both & (np.abs(a - c) > 1e-6)
        da, dc = U.daily_energy(out["raw"]), U.daily_energy(out["cleaned"])
        dd = ((da.isna() != dc.isna()) | ((da - dc).abs() > 1e-6)).sum()
        rows.append(dict(building_id=b, hours_diff_before_L2=int(pre.sum() + pre_val.sum()), hours_diff_after_L2=int(diff_nan.sum() + diff_val.sum()), days_diff_after_L2=int(dd)))
    t = pd.DataFrame(rows); wcsv(t, "raw_vs_cleaned.csv")
    print("toà có giờ khác trước L2:", (t.hours_diff_before_L2 > 0).sum(), "| sau L2:", (t.hours_diff_after_L2 > 0).sum(), "| ngày khác sau L2:", (t.days_diff_after_L2 > 0).sum(),
          "| tổng giờ khác trước/sau:", t.hours_diff_before_L2.sum(), t.hours_diff_after_L2.sum())


if __name__ == "__main__":
    T = dict(t1=t1, t2=t2, t3=t3, t4=t4, t5=t5, t6=t6, t7=t7, t8=t8, t9=t9)
    for k in (T if sys.argv[1] == "all" else sys.argv[1:]):
        t0 = time.time(); T[k](); print(k, "xong", round(time.time() - t0, 1), "s")
