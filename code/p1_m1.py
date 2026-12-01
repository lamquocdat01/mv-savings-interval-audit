"""N01 P1 Việc 4–5 — M1 (a)(c) một toà và (b) danh mục. KHÁM PHÁ. Theo DESIGN_P1_N01.md §3–4.
python p1_m1.py single     → P1/m1_single.csv (+ cache _data/N01/p1_loso_{combo}.parquet)
python p1_m1.py portfolio  → P1/m1_portfolio.csv, P1/m1_common_shift.csv, P1/fig_portfolio_halfwidth.png/.csv
"""
import sys, numpy as np, pandas as pd
import p1_common as U

ALPHA = U.ALPHA; METHODS = ["ASH", "NW", "BAY"]
COMBOS_SINGLE = [("cleaned", "L1"), ("raw", "L2")]
GROUPS = ["global", "use", "cv", "rho", "cv_use2"]


def load(ver, rule):
    x = pd.read_csv(U.D / f"p1_intervals_{ver}_{rule}.csv")
    x = x[x.method.isin(METHODS)].copy()
    x["usage"] = x.building_id.map(U.META.primaryspaceusage).fillna("Other")
    x["c"] = (x.lower + x.upper) / 2; x["h"] = (x.upper - x.lower) / 2
    return x


def assign_groups(cal, te, g):
    """Trả nhãn nhóm cho cal, te; ngưỡng tính trên cal."""
    if g == "global":
        return pd.Series("all", cal.index), pd.Series("all", te.index)
    if g == "use":
        f = lambda d: d.usage.where(d.usage.isin(["Education", "Office"]), "Other")
        return f(cal), f(te)
    if g in ("cv", "rho"):
        col = "cv_rmse_pct" if g == "cv" else "rho_hat"; q = cal[col].quantile([1 / 3, 2 / 3]).values
        f = lambda d: pd.cut(d[col], [-np.inf, q[0], q[1], np.inf], labels=["T1", "T2", "T3"]).astype(str)
        return f(cal), f(te)
    if g == "cv_use2":
        q = cal.cv_rmse_pct.quantile([1 / 3, 2 / 3]).values
        f = lambda d: pd.cut(d.cv_rmse_pct, [-np.inf, q[0], q[1], np.inf], labels=["T1", "T2", "T3"]).astype(str) + "_" + np.where(d.usage == "Education", "Edu", "Non")
        return f(cal), f(te)


def calib(cal, score):
    """Trả tham số hiệu chỉnh từ tập hiệu chỉnh."""
    if score == "S1": return dict(q=U.conformal_q((cal.c.abs() / cal.h).values, 1 - ALPHA))
    if score == "S2":
        r = np.sort((cal.c / cal.h).values); n = len(r)
        klo = int(np.ceil((n + 1) * ALPHA / 2)); khi = int(np.ceil((n + 1) * (1 - ALPHA / 2)))
        return dict(qlo=r[max(klo, 1) - 1], qhi=r[min(khi, n) - 1] if khi <= n else np.inf)
    if score == "S3": return dict(q=U.conformal_q((cal.c.abs() / cal.E_actual).values, 1 - ALPHA))


def apply(te, score, par):
    if score == "S1":
        lo, hi = te.c - par["q"] * te.h, te.c + par["q"] * te.h; minc = par["q"] * te.h
    elif score == "S2":
        lo, hi = te.c - par["qhi"] * te.h, te.c - par["qlo"] * te.h; minc = par["qhi"] * te.h
    else:
        lo, hi = te.c - par["q"] * te.E_actual, te.c + par["q"] * te.E_actual; minc = par["q"] * te.E_actual
    return lo, hi, minc


def loso_single(x, score, group, min_cell=40):
    """x: một (direction, period, method). Trả dataframe từng toà với khoảng sau hiệu chỉnh."""
    out = []
    for site in sorted(x.site_id.unique()):
        cal = x[x.site_id != site]; te = x[x.site_id == site].copy()
        gc, gt = assign_groups(cal, te, group); glob = calib(cal, score)
        te["cell"] = gt.values; te["fallback"] = False
        lo = pd.Series(np.nan, te.index); hi = lo.copy(); mc = lo.copy(); qv = lo.copy()
        for cell in te.cell.unique():
            m = te.cell == cell; cc = cal[gc == cell]
            par = calib(cc, score) if len(cc) >= min_cell else glob
            te.loc[m, "fallback"] = len(cc) < min_cell
            l, h, c = apply(te[m], score, par); lo[m], hi[m], mc[m] = l, h, c
            qv[m] = par.get("q", par.get("qhi"))
        te["lo_cal"], te["hi_cal"], te["minclaim"], te["qhat"] = lo, hi, mc, qv
        te["covered_cal"] = (te.lo_cal <= 0) & (te.hi_cal >= 0)
        te["half_cal_pct"] = (te.hi_cal - te.lo_cal) / 2 / te.E_actual * 100
        te["minclaim_pct"] = te.minclaim / te.E_actual * 100
        out.append(te)
    return pd.concat(out)


def single():
    rows, caches = [], []
    for ver, rule in COMBOS_SINGLE:
        x = load(ver, rule)
        for (dr, per, m), g in x.groupby(["direction", "period_m", "method"]):
            for score in ("S1", "S2", "S3"):
                for grp in GROUPS:
                    r = loso_single(g, score, grp)
                    r = r.assign(version=ver, rule=rule, score=score, group=grp)
                    if grp == "global": caches.append(r)
                    for site, gs in [("POOLED", r)] + list(r.groupby("site_id")):
                        k = int(gs.covered_cal.sum()); n = len(gs); lo, hi = U.wilson(k, n)
                        rows.append(dict(version=ver, rule=rule, direction=dr, period_m=per, method=m, score=score, group=grp, heldout_site=site,
                                         n=n, coverage_raw=float(gs.contains0.mean()), coverage_cal=k / n, wilson_lo=lo, wilson_hi=hi,
                                         half_median_pct=gs.half_cal_pct.median(), half_q25_pct=gs.half_cal_pct.quantile(.25), half_q75_pct=gs.half_cal_pct.quantile(.75),
                                         minclaim_median_pct=gs.minclaim_pct.median(), minclaim_q25_pct=gs.minclaim_pct.quantile(.25), minclaim_q75_pct=gs.minclaim_pct.quantile(.75),
                                         qhat_median=gs.qhat.median(), frac_fallback=float(gs.fallback.mean())))
    s = pd.DataFrame(rows); U.write_csv(s, U.P1 / "m1_single.csv", float_format="%.4f")
    pd.concat(caches).to_parquet(U.D / "p1_loso_single_global.parquet")
    p = s[(s.heldout_site == "POOLED") & (s.period_m == 12)]
    ok = p[(p.coverage_cal >= 0.93) & (p.half_median_pct <= 15)]
    both = ok.groupby(["version", "rule", "method", "score", "group"]).direction.nunique()
    print(p[(p.version == "cleaned") & (p.group == "global")][["direction", "method", "score", "coverage_cal", "wilson_lo", "half_median_pct", "minclaim_median_pct", "qhat_median"]].round(3).to_string())
    print("best half (cov>=.93) per direction, cleaned L1:")
    q = p[(p.version == "cleaned") & (p.coverage_cal >= 0.93)].sort_values("half_median_pct").groupby("direction").head(3)
    print(q[["direction", "method", "score", "group", "coverage_cal", "half_median_pct"]].round(3).to_string())
    print("G2(c) PASS:", bool((both == 2).any()), list(both[both == 2].index)[:5])


# ---------------- danh mục ----------------
def site_folds_3(x):
    """Chia 9 site thành 3 nhóm cân số toà (tham lam theo số toà giảm dần)."""
    cnt = x.groupby("site_id").building_id.nunique().sort_values(ascending=False)
    groups, sizes = [[], [], []], [0, 0, 0]
    for s, n in cnt.items():
        i = int(np.argmin(sizes)); groups[i].append(s); sizes[i] += n
    return groups


def port_eval(cal, te, N, seed, kind_tag):
    """cal, te: dataframe toà (1 phương pháp, 1 chiều, 12 th). Trả dict 3 loại khoảng trên 2.000 danh mục kiểm."""
    rng = np.random.default_rng(seed)
    def draw(d, by_site):
        if by_site:
            sites = [s for s, g in d.groupby("site_id") if len(g) >= N]
            if not sites: return None
            w = np.array([len(d[d.site_id == s]) for s in sites], float); w /= w.sum()
            pick = rng.choice(len(sites), size=2000, p=w); idx = []
            pos = {s: np.where(d.site_id.values == s)[0] for s in sites}
            for k in pick: idx.append(rng.choice(pos[sites[k]], N, replace=False))
            return np.array(idx)
        if len(d) < N: return None
        return np.array([rng.choice(len(d), N, replace=False) for _ in range(2000)])
    by_site = kind_tag == "same_site"
    ic, it = draw(cal, by_site), draw(te, by_site)
    if ic is None or it is None: return None
    def sums(d, idx):
        c = d.c.values[idx].sum(1); E = d.E_actual.values[idx].sum(1)
        se = np.sqrt(((d.h.values / d.q.values)[idx] ** 2).sum(1)); return c, E, 1.959964 * se
    cc, Ec, hc = sums(cal, ic); ct, Et, ht = sums(te, it)
    q1 = U.conformal_q((cal.c.abs() / cal.h).values, 1 - ALPHA)       # q̂ một toà (S1) trên tập hiệu chỉnh
    qP = U.conformal_q(np.abs(cc) / hc, 1 - ALPHA)                    # q̂ cấp danh mục
    res = {}
    for name, h in (("i_sum_raw", ht), ("ii_inflate_single", q1 * ht), ("iii_portfolio_conformal", qP * ht)):
        res[name] = dict(covered=int((np.abs(ct) <= h).sum()), n=len(ct), half_pct=h / Et * 100, q1=q1, qP=qP)
    return res


def portfolio():
    x = load("cleaned", "L1"); x = x[x.period_m == 12]
    rows, shift = [], []
    for dr in ("forward", "reverse"):
        for m in METHODS:
            g = x[(x.direction == dr) & (x.method == m)].reset_index(drop=True)
            tot = g.savings.sum() / g.E_actual.sum() * 100
            shift.append(dict(direction=dr, method=m, site_id="ALL", n=len(g), common_shift_pct=tot))
            for s, gs in g.groupby("site_id"): shift.append(dict(direction=dr, method=m, site_id=s, n=len(gs), common_shift_pct=gs.savings.sum() / gs.E_actual.sum() * 100))
            folds3 = site_folds_3(g)
            for N in (5, 10, 20, 50, 100):
                for kind in ("same_site", "mixed_site"):
                    agg = {}
                    folds = [([s], [t for t in U.KHAM_PHA if t != s]) for s in sorted(g.site_id.unique())] if kind == "same_site" else \
                            [(folds3[i], [s for j in range(3) if j != i for s in folds3[j]]) for i in range(3)]
                    skipped = []
                    for fi, (test_sites, cal_sites) in enumerate(folds):
                        te = g[g.site_id.isin(test_sites)]; cal = g[g.site_id.isin(cal_sites)]
                        r = port_eval(cal.reset_index(drop=True), te.reset_index(drop=True), N, 20261201 + N + fi * 1000, kind)
                        if r is None: skipped.append("+".join(test_sites)); continue
                        for k, v in r.items():
                            a = agg.setdefault(k, dict(cov=0, n=0, half=[], q1=[], qP=[]))
                            a["cov"] += v["covered"]; a["n"] += v["n"]; a["half"].append(v["half_pct"]); a["q1"].append(v["q1"]); a["qP"].append(v["qP"])
                    for k, a in agg.items():
                        hh = np.concatenate(a["half"]); lo, hi = U.wilson(a["cov"], a["n"])
                        rows.append(dict(direction=dr, method=m, N=N, kind=kind, interval=k, n_test_portfolios=a["n"], n_folds_used=len(a["half"]),
                                         folds_skipped=";".join(skipped), coverage=a["cov"] / a["n"], wilson_lo=lo, wilson_hi=hi,
                                         half_median_pct=float(np.median(hh)), half_q25_pct=float(np.quantile(hh, .25)), half_q75_pct=float(np.quantile(hh, .75)),
                                         q1_median=float(np.median(a["q1"])), qP_median=float(np.median(a["qP"]))))
    s = pd.DataFrame(rows); U.write_csv(s, U.P1 / "m1_portfolio.csv", float_format="%.4f")
    U.write_csv(pd.DataFrame(shift), U.P1 / "m1_common_shift.csv", float_format="%.4f")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    f = s[s.method == "ASH"]; U.write_csv(f, U.P1 / "fig_portfolio_halfwidth.csv", float_format="%.4f")
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, kind in zip(axs, ("same_site", "mixed_site")):
        for (dr, iv), gg in f[f.kind == kind].groupby(["direction", "interval"]):
            gg = gg.sort_values("N"); ax.plot(gg.N, gg.half_median_pct, marker="o", ls="-" if dr == "forward" else "--", label=f"{iv} · {dr}")
            for _, r in gg.iterrows():
                if r.coverage < 0.93: ax.plot(r.N, r.half_median_pct, "rx", ms=9)
        ax.axhline(5, c="k", lw=0.8, ls=":"); ax.set_xscale("log"); ax.set_xticks([5, 10, 20, 50, 100]); ax.set_xticklabels([5, 10, 20, 50, 100])
        ax.set_title(f"ASHRAE-14, {kind} (x đỏ: coverage < 93 %)", fontsize=9); ax.set_xlabel("N toà trong danh mục")
    axs[0].set_ylabel("Nửa độ rộng trung vị (% tiêu thụ danh mục)"); axs[1].legend(fontsize=6)
    fig.suptitle("KHÁM PHÁ — placebo, 9 site BDG2, 12 tháng", fontsize=9); fig.tight_layout(); fig.savefig(U.P1 / "fig_portfolio_halfwidth.png", dpi=140)
    ok = s[(s.N <= 50) & (s.coverage >= 0.93) & (s.half_median_pct <= 5)]
    both = ok.groupby(["method", "interval", "kind", "N"]).direction.nunique()
    print(s[(s.method == "ASH")][["direction", "N", "kind", "interval", "coverage", "half_median_pct", "qP_median", "folds_skipped"]].round(3).to_string())
    print(pd.DataFrame(shift).query("site_id=='ALL'").round(3).to_string())
    print("G2(b) PASS:", bool((both == 2).any()), list(both[both == 2].index))


if __name__ == "__main__":
    {"single": single, "portfolio": portfolio}[sys.argv[1]]()
