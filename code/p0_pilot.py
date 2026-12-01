"""N01 P0 Việc 7 — hai phép thử rẻ (THĂM DÒ) trên 9 site khám phá, tập mở rộng 633 toà của S0.
1) Chiều ngược: baseline 2017 → báo cáo 2016 (3/6/12 tháng từ 2016-01-01), ASH / NW / BAY (+ OLS tham chiếu), thiết kế y hệt prereg S0.
2) LOSO: điểm số |Ŝ| / nửa độ rộng (12 tháng), phân vị ⌈(n+1)·0,95⌉/n trên 8 site → hệ số phóng cho site thứ 9; lặp 9 lần; cả hai chiều.
Dùng: python p0_pilot.py reverse   (tính, ghi cache _data/N01/pilot_reverse_intervals.csv)
      python p0_pilot.py summarize (từ cache → P0/pilot_*.csv)
"""
import sys, pathlib, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy import stats
import s0_core as C
import s0_summarize as SM

SEED = 20261130; NSAMP = 10000
D = pathlib.Path(r"D:/NEW60/_data/N01")
S0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/s0")
P0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/P0")
META = pd.read_csv(r"D:/NEW60/_data/verify/bdg2/metadata.csv").set_index("building_id")
SPLIT = pd.read_csv(P0 / "SITE_SPLIT_N01.csv")
KHAM_PHA = set(SPLIT[SPLIT.role == "kham_pha"].site_id)
REV = dict(base=("2017-01-01", "2017-12-31"), periods={3: "2016-03-31", 6: "2016-06-30", 12: "2016-12-31"}, start="2016-01-01")
PRIMARY = {("ASH", "t"), ("NW", "L4"), ("BAY", "AR1-1")}


def run_rev(args):
    idx, bid, Eser, Tser = args
    df = pd.DataFrame({"E": Eser, "T": Tser})
    base = df.loc[REV["base"][0]:REV["base"][1]].dropna()
    y, T, dow = base.E.values.astype(float), base["T"].values.astype(float), base.index.dayofweek.values
    n = len(y); Ebar = y.mean()
    sel = C.select_model(T, dow, y, True); s, th, tc = sel["struct"], sel["th"], sel["tc"]
    X = C.design(T, dow, s, th, tc); b, r, sse = C.ols(X, y); p, nf = sel["p"], X.shape[1]
    sigma = np.sqrt(sse / (n - p)); rho = C.acf1(r); L = int(np.floor(n ** 0.25))
    try:
        fit = C.bayes_fit(T, dow, y / Ebar, s, th, tc, True); err = ""
    except Exception as ex:
        fit = None; err = repr(ex)[:120]
    rows = []
    common = dict(building_id=bid, site_id=META.loc[bid, "site_id"], primaryspaceusage=META.loc[bid, "primaryspaceusage"], direction="reverse_2017to2016",
                  variant="main", struct=s, theta_h=th, theta_c=tc, n_base=n, rho_hat=rho, cv_rmse_pct=sigma / Ebar * 100, p=p)
    for per, end in REV["periods"].items():
        ob = df.loc[REV["start"]:end].dropna()
        To, do, Eo = ob["T"].values.astype(float), ob.index.dayofweek.values, ob.E.values.astype(float)
        m = len(Eo); Eact = Eo.sum(); Xo = C.design(To, do, s, th, tc); Ehat = float((Xo @ b).sum()); S = Ehat - Eact
        br = dict(common, period_m=per, m_obs=m, E_actual=Eact, E_pred=Ehat)
        hw, q, _ = C.ashrae_halfwidth(sigma, rho, n, m, Ehat / m, Ebar, p, "t")
        rows.append(dict(br, method="ASH", sub="t", **C.interval_metrics(S, S - hw, S + hw, Eact, q=q)))
        qn = stats.t.ppf(0.975, n - nf)
        hw = qn * np.sqrt(max(C.nw_var_total(X, r, Xo, L), 0))
        rows.append(dict(br, method="NW", sub=f"L{L}", **C.interval_metrics(S, S - hw, S + hw, Eact, q=qn)))
        hw = qn * np.sqrt(C.ols_var_total(X, r, Xo))
        rows.append(dict(br, method="OLS_ref", sub="iid", **C.interval_metrics(S, S - hw, S + hw, Eact, q=qn)))
        if fit is not None:
            rng = np.random.default_rng(SEED + idx + per * 1000000 + 500000)
            Sb = C.bayes_totals(fit, To, do, s, NSAMP, rng) * Ebar - Eact
            lo, hi = np.percentile(Sb, [2.5, 97.5])
            rows.append(dict(br, method="BAY", sub="AR1-1", **C.interval_metrics(float(Sb.mean()), lo, hi, Eact, q=1.959964)))
        else:
            rows.append(dict(br, method="BAY", sub="AR1-1", error=err))
    return rows


def reverse():
    wd = pd.read_parquet(D / "weather_daily.parquet"); daily = pd.read_parquet(D / "daily_ext.parquet")
    cols = [b for b in daily.columns if META.loc[b, "site_id"] in KHAM_PHA]
    assert len(cols) == daily.shape[1], "tập mở rộng chứa site ngoài 9 site khám phá"
    jobs = [(i, b, daily[b], wd[META.loc[b, "site_id"]].reindex(daily.index)) for i, b in enumerate(cols)]
    with Pool(8) as pool:
        res = pool.map(run_rev, jobs, chunksize=4)
    out = pd.DataFrame([r for rr in res for r in rr])
    out.to_csv(D / "pilot_reverse_intervals.csv", index=False, float_format="%.6g")
    print("reverse rows", out.shape, "buildings", out.building_id.nunique())


def norm_primary(x):
    x = x[x.apply(lambda r: (r.method, r["sub"]) in PRIMARY, axis=1)].copy()
    x["sub"] = x["sub"].replace({"L4": "L4"}); return x


def loso(x, direction):
    """x: hàng 12 tháng, 1 phương pháp. Điểm số = |Ŝ − 0| quanh tâm khoảng / nửa độ rộng (BAY: tâm = trung điểm)."""
    x = x.copy(); half = (x.upper - x.lower) / 2; centre = (x.upper + x.lower) / 2
    x["score"] = centre.abs() / half; x["half_pct"] = half / x.E_actual * 100
    rows = []; allcov = []
    for site in sorted(x.site_id.unique()):
        cal = x[x.site_id != site].score.values; te = x[x.site_id == site]
        n = len(cal); k = int(np.ceil((n + 1) * 0.95))
        qhat = np.sort(cal)[min(k, n) - 1] if k <= n else np.inf
        cov = (te.score <= qhat).values; allcov += list(cov)
        lo, hi = SM.wilson(cov.sum(), len(cov))
        rows.append(dict(direction=direction, method=x.method.iloc[0], heldout_site=site, n_cal=n, n_test=len(te), inflation_qhat=qhat,
                         coverage_raw=float((te.score <= 1).mean()), coverage_after=cov.mean(), wilson_lo=lo, wilson_hi=hi,
                         median_half_pct_before=float(te.half_pct.median()), median_half_pct_after=float((te.half_pct * qhat).median())))
    allcov = np.array(allcov); lo, hi = SM.wilson(allcov.sum(), len(allcov)); r = pd.DataFrame(rows)
    pooled = dict(direction=direction, method=x.method.iloc[0], heldout_site="POOLED", n_cal=np.nan, n_test=len(allcov),
                  inflation_qhat=float(r.inflation_qhat.median()), coverage_raw=float((x.score <= 1).mean()), coverage_after=allcov.mean(),
                  wilson_lo=lo, wilson_hi=hi, median_half_pct_before=float(x.half_pct.median()),
                  median_half_pct_after=float(np.median(np.concatenate([(x[x.site_id == s].half_pct * q).values for s, q in zip(r.heldout_site, r.inflation_qhat)]))))
    return pd.concat([r, pd.DataFrame([pooled])], ignore_index=True)


def summarize():
    fw = pd.read_csv(S0 / "intervals_ext.csv"); fw = fw[fw.variant == "main"].copy(); fw["direction"] = "forward_2016to2017"
    rv = pd.read_csv(D / "pilot_reverse_intervals.csv")
    both = pd.concat([norm_primary(fw), norm_primary(rv)], ignore_index=True)
    both["miss_upper_lt0"] = both.upper < 0; both["sav_pct"] = both.savings / both.E_actual * 100
    s = SM.summarize(both.assign(set="ext633", variant="main"), keys=("direction", "method", "period_m"))
    ex = both.groupby(["direction", "method", "period_m"]).agg(miss_claim_lower_gt0=("claim", "mean"), miss_upper_lt0=("miss_upper_lt0", "mean"),
                                                                 pseudo_savings_pct_median=("sav_pct", "median")).reset_index()
    s = s.merge(ex, on=["direction", "method", "period_m"])
    s.to_csv(P0 / "pilot_reverse_summary.csv", index=False, float_format="%.4f")
    # bảng chéo 12 tháng: trạng thái xuôi × ngược
    def state(d): return np.where(d.claim, "claim(L>0)", np.where(d.upper < 0, "tang(U<0)", "phu"))
    ct = []
    for m in ["ASH", "NW", "BAY"]:
        a = both[(both.method == m) & (both.period_m == 12)]
        f = a[a.direction.str.startswith("forward")].set_index("building_id"); r = a[a.direction.str.startswith("reverse")].set_index("building_id")
        ids = f.index.intersection(r.index)
        t = pd.crosstab(pd.Series(state(f.loc[ids]), name="xuoi_2016to2017"), pd.Series(state(r.loc[ids]), name="nguoc_2017to2016"))
        t = t.stack().rename("n").reset_index(); t.insert(0, "method", m); ct.append(t)
    pd.concat(ct).to_csv(P0 / "pilot_reverse_crosstab_12m.csv", index=False)
    # LOSO
    lo = [loso(both[(both.direction == d) & (both.method == m) & (both.period_m == 12)], d)
          for d in ("forward_2016to2017", "reverse_2017to2016") for m in ("ASH", "NW", "BAY")]
    pd.concat(lo).to_csv(P0 / "pilot_loso_summary.csv", index=False, float_format="%.4f")
    print(s[s.period_m == 12][["direction", "method", "n", "coverage", "cov_wilson_lo", "cov_wilson_hi", "false_claim", "miss_upper_lt0", "pseudo_savings_pct_median", "width_median_pct"]].round(3).to_string())
    print(pd.concat(ct).to_string())
    L = pd.concat(lo); print(L[L.heldout_site == "POOLED"].round(3).to_string())


if __name__ == "__main__":
    {"reverse": reverse, "summarize": summarize}[sys.argv[1]]()
