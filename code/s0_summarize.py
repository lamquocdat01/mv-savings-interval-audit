"""N01 S0 — B3 tổng hợp: coverage_summary.csv (Wilson + bootstrap theo toà), bảng phụ, 3 hình (PNG + CSV dữ liệu)."""
import pathlib, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

S0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/s0")
SEED_BOOT = 20261131; B = 2000
PRIMARY = {("ASH", "t"), ("NW", "L4"), ("BAY", "AR1-1")}
LABEL = {"ASH": "ASHRAE-14 FSU", "NW": "Newey–West (L=4)", "BAY": "Bayes AR(1)-1"}


def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / d
    return c - h, c + h


def summarize(x, rng_seed=SEED_BOOT, keys=("set", "variant", "method", "sub", "period_m")):
    rows = []
    for k, g in x.groupby(list(keys)):
        g = g.sort_values("building_id")
        c = g.contains0.astype(float).values; f = g.claim.astype(float).values; w = g.width_pct.values
        wk = g.winkler_pct.values; n = len(g)
        lo, hi = wilson(c.sum(), n); flo, fhi = wilson(f.sum(), n)
        rng = np.random.default_rng(rng_seed)
        idx = rng.integers(0, n, size=(B, n))
        bc, bf, bw = c[idx].mean(1), f[idx].mean(1), np.median(w[idx], axis=1)
        rows.append(dict(zip(keys, k), n=n, coverage=c.mean(), cov_wilson_lo=lo, cov_wilson_hi=hi,
                         cov_boot_lo=np.percentile(bc, 2.5), cov_boot_hi=np.percentile(bc, 97.5),
                         false_claim=f.mean(), fc_wilson_lo=flo, fc_wilson_hi=fhi,
                         fc_boot_lo=np.percentile(bf, 2.5), fc_boot_hi=np.percentile(bf, 97.5),
                         width_median_pct=np.median(w), width_boot_lo=np.percentile(bw, 2.5), width_boot_hi=np.percentile(bw, 97.5),
                         winkler_mean_pct=wk.mean(), winkler_median_pct=np.median(wk),
                         z_mean=g.z_norm.mean(), z_sd=g.z_norm.std(ddof=1), savings_pct_median=np.median(g.savings / g.E_actual * 100)))
    return pd.DataFrame(rows)


def main():
    x = pd.read_csv(S0 / "intervals_by_building.csv")
    summ = summarize(x)
    summ.to_csv(S0 / "coverage_summary.csv", index=False, float_format="%.4f")
    prim = x[(x.variant == "main") & x.apply(lambda r: (r.method, r["sub"]) in PRIMARY, axis=1)]

    # ---- tiêu chí ASHRAE-14 (CV/NMBE) — theo toà ----
    bld = prim.drop_duplicates("building_id")[["building_id", "cv_rmse_pct", "nmbe_pct"]]
    crit = []
    for name, cvt, nmt in (("hourly_thresholds_CV30_NMBE10", 30, 10), ("monthly_thresholds_CV15_NMBE5", 15, 5)):
        ok = set(bld[(bld.cv_rmse_pct <= cvt) & (bld.nmbe_pct.abs() <= nmt)].building_id)
        crit.append(dict(criterion=name, n_pass=len(ok), n_fail=len(bld) - len(ok), frac_pass=len(ok) / len(bld)))
        y = prim.copy(); y["g14_pass"] = y.building_id.isin(ok)
        s = summarize(y, keys=("method", "period_m", "g14_pass"))
        s.insert(0, "criterion", name); crit.append(s)
    pd.DataFrame([c for c in crit if isinstance(c, dict)]).to_csv(S0 / "ashrae14_criteria_pass.csv", index=False, float_format="%.4f")
    pd.concat([c for c in crit if isinstance(c, pd.DataFrame)]).to_csv(S0 / "coverage_by_g14_pass.csv", index=False, float_format="%.4f")

    # ---- theo site / loại toà (phụ) ----
    summarize(prim, keys=("method", "period_m", "site_id")).to_csv(S0 / "coverage_by_site.csv", index=False, float_format="%.4f")
    summarize(prim, keys=("method", "period_m", "primaryspaceusage")).to_csv(S0 / "coverage_by_usage.csv", index=False, float_format="%.4f")

    # ---- Hình 1: coverage theo độ dài kỳ ----
    f1 = summ[(summ.variant == "main") & summ.apply(lambda r: (r.method, r["sub"]) in PRIMARY, axis=1)]
    f1.to_csv(S0 / "fig1_coverage_by_period.csv", index=False, float_format="%.4f")
    fig, ax = plt.subplots(figsize=(6, 4))
    for i, (m, g) in enumerate(f1.groupby("method")):
        g = g.sort_values("period_m"); off = (i - 1) * 0.25
        ax.errorbar(g.period_m + off, g.coverage * 100, yerr=[(g.coverage - g.cov_wilson_lo) * 100, (g.cov_wilson_hi - g.coverage) * 100],
                    marker="o", capsize=3, label=LABEL[m])
    ax.axhline(95, ls="--", c="k", lw=1, label="danh nghĩa 95 %"); ax.axhline(93, ls=":", c="r", lw=1, label="ngưỡng K1 93 %")
    ax.set_xticks([3, 6, 12]); ax.set_xlabel("Độ dài kỳ báo cáo (tháng, từ 2017-01-01)"); ax.set_ylabel("Coverage (%)")
    ax.set_ylim(0, 100); ax.set_title(f"BDG2, n = {int(f1.n.iloc[0])} toà, Wilson CI 95 %"); ax.legend(fontsize=8, loc="lower left")
    fig.tight_layout(); fig.savefig(S0 / "fig1_coverage_by_period.png", dpi=150); plt.close(fig)

    # ---- Hình 2: savings chuẩn hoá ----
    f2 = prim[prim.period_m == 12][["building_id", "method", "z_norm"]]
    f2.to_csv(S0 / "fig2_z_norm_12m.csv", index=False, float_format="%.4f")
    fig, axs = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    xs = np.linspace(-6, 6, 200)
    for ax, m in zip(axs, ["ASH", "NW", "BAY"]):
        z = f2[f2.method == m].z_norm.clip(-10, 10)
        ax.hist(z, bins=np.arange(-10, 10.5, 1), density=True, alpha=0.6)
        ax.plot(xs, stats.norm.pdf(xs), "k-", lw=1); ax.set_title(f"{LABEL[m]}\nSD(z) = {f2[f2.method == m].z_norm.std():.2f}", fontsize=9)
        ax.set_xlabel("z = Ŝ / SE (12 tháng; cắt ±10)")
    axs[0].set_ylabel("mật độ"); fig.tight_layout(); fig.savefig(S0 / "fig2_z_norm_12m.png", dpi=150); plt.close(fig)

    # ---- Hình 3: coverage theo site ----
    f3 = summarize(prim[prim.period_m == 12], keys=("method", "site_id"))
    f3.to_csv(S0 / "fig3_coverage_by_site_12m.csv", index=False, float_format="%.4f")
    sites = sorted(f3.site_id.unique()); fig, ax = plt.subplots(figsize=(6, 3.5))
    for i, m in enumerate(["ASH", "NW", "BAY"]):
        g = f3[f3.method == m].set_index("site_id").reindex(sites)
        ax.bar(np.arange(len(sites)) + (i - 1) * 0.27, g.coverage * 100, width=0.27, label=LABEL[m],
               yerr=[(g.coverage - g.cov_wilson_lo) * 100, (g.cov_wilson_hi - g.coverage) * 100], capsize=2)
    ax.set_xticks(range(len(sites))); ax.set_xticklabels([f"{s}\n(n={int(f3[f3.site_id == s].n.iloc[0])})" for s in sites])
    ax.axhline(95, ls="--", c="k", lw=1); ax.axhline(93, ls=":", c="r", lw=1); ax.set_ylabel("Coverage 12 tháng (%)"); ax.set_ylim(0, 105)
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(S0 / "fig3_coverage_by_site_12m.png", dpi=150); plt.close(fig)

    # ---- tập mở rộng (phụ): tổng + theo % thiếu ----
    pe = S0 / "intervals_ext.csv"
    if pe.exists():
        e = pd.read_csv(pe)
        summarize(e).to_csv(S0 / "coverage_summary_ext.csv", index=False, float_format="%.4f")
        mf = pd.read_csv(S0 / "buildings_ext.csv").set_index("building_id").missing_frac
        ep = e[(e.variant == "main") & e.apply(lambda r: (r.method, r["sub"]) in PRIMARY, axis=1)].copy()
        ep["missing_bin"] = pd.cut(ep.building_id.map(mf) * 100, [-0.001, 0.0, 0.25, 0.5, 1.0], labels=["0", "(0,0.25]", "(0.25,0.5]", "(0.5,1]"])
        summarize(ep, keys=("method", "period_m", "missing_bin")).to_csv(S0 / "coverage_ext_by_missing.csv", index=False, float_format="%.4f")
        summarize(ep, keys=("method", "period_m", "site_id")).to_csv(S0 / "coverage_ext_by_site.csv", index=False, float_format="%.4f")
    print(f1[["method", "period_m", "n", "coverage", "cov_wilson_lo", "cov_wilson_hi", "cov_boot_lo", "cov_boot_hi", "false_claim", "width_median_pct"]].round(3).to_string())


if __name__ == "__main__":
    main()
