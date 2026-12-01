"""N01 P2 Việc 4.6 — P2/numbers.json (mọi số dùng trong báo cáo/bài, kèm file nguồn) + 4 hình (PNG + CSV)."""
import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import p1_common as U

R = U.ROOT; P2 = R / "P2"; N = {}


def put(key, value, source, note=""):
    if isinstance(value, (np.floating, np.integer)): value = value.item()
    N[key] = dict(value=float(value) if isinstance(value, float) else value, source=source, note=note)


def main():
    cov = pd.read_csv(P2 / "coverage_holdout.csv"); H = pd.read_csv(P2 / "h_tests.csv")
    fc = pd.read_csv(P2 / "filter_counts.csv"); ex = U.read_csv(P2 / "explore_screen.csv")
    sub = pd.read_csv(P2 / "sub_sensitivity.csv"); imp = pd.read_csv(P2 / "sub_implant.csv"); prt = pd.read_csv(P2 / "sub_portfolio.csv")
    use = pd.read_csv(P2 / "sub_usage.csv"); uh = pd.read_csv(P2 / "uci_holdout_yearpairs.csv"); ue = U.read_csv(U.P1 / "uci_yearpairs.csv")
    # lọc
    for r in fc.itertuples():
        put(f"filter.{r.variant}.{r.site_id}.candidates", int(r.n_candidates), "P2/filter_counts.csv")
        put(f"filter.{r.variant}.{r.site_id}.kept", int(getattr(r, "n_kept", 0)), "P2/filter_counts.csv")
    # coverage giữ kín
    for r in cov[cov.set == "holdout_pooled"].itertuples():
        k = f"hold.{r.direction}.{r.period_m}.{r.method}"
        put(k + ".n", int(r.n), "P2/coverage_holdout.csv"); put(k + ".coverage", r.coverage, "P2/coverage_holdout.csv")
        put(k + ".wilson_lo", r.wilson_lo, "P2/coverage_holdout.csv"); put(k + ".wilson_hi", r.wilson_hi, "P2/coverage_holdout.csv")
        put(k + ".false_claim", r.false_claim, "P2/coverage_holdout.csv")
        if r.method != "OLS_ref":
            for f in ("boot_lo", "boot_hi", "coverage_cal", "cal_wilson_lo", "cal_wilson_hi", "minclaim_median_pct", "minclaim_boot_lo", "minclaim_boot_hi",
                      "miss_upper_lt0", "common_shift_kwh_pct", "placebo_savings_median_pct"):
                put(k + "." + f, getattr(r, f), "P2/coverage_holdout.csv")
    for r in cov[(cov.set == "holdout_site") & (cov.period_m == 12)].itertuples():
        k = f"hold_site.{r.site_id}.{r.direction}.{r.method}"
        for f in ("n", "coverage", "coverage_cal", "minclaim_median_pct"): put(k + "." + f, getattr(r, f), "P2/coverage_holdout.csv")
    # giả thuyết
    for r in H.itertuples():
        k = f"H.{r.hyp}.{r.method}.{r.direction}"
        put(k + ".value", r.value, "P2/h_tests.csv"); put(k + ".pass", bool(r.pass_), "P2/h_tests.csv")
        if not pd.isna(r.ci_lo): put(k + ".ci_lo", r.ci_lo, "P2/h_tests.csv"); put(k + ".ci_hi", r.ci_hi, "P2/h_tests.csv")
    # khám phá tương ứng (raw×L2, K0)
    for r in ex[(ex.screen == "K0")].itertuples():
        k = f"explore.{r.direction}.{r.period_m}.{r.method}"
        for f in ("n", "coverage", "wilson_lo", "wilson_hi", "false_claim", "qhat_S1", "minclaim_median_pct", "common_shift_median_pct", "common_shift_kwh_pct"):
            put(k + "." + f, getattr(r, f), "P2/explore_screen.csv")
    for r in ex[(ex.screen != "K0") & (ex.period_m == 12) & (ex.method == "ASH")].itertuples():
        put(f"explore.{r.screen}.{r.direction}.ASH.n_dropped", int(r.n_dropped), "P2/explore_screen.csv")
        put(f"explore.{r.screen}.{r.direction}.ASH.coverage", r.coverage, "P2/explore_screen.csv")
        put(f"explore.{r.screen}.{r.direction}.ASH.minclaim_median_pct", r.minclaim_median_pct, "P2/explore_screen.csv")
    # độ nhạy giữ kín
    for r in sub.itertuples():
        k = f"sens.{r.set}.{r.direction}.{r.method}"
        for f in ("n", "coverage", "wilson_hi", "coverage_cal", "minclaim_median_pct"): put(k + "." + f, getattr(r, f), "P2/sub_sensitivity.csv")
        if not pd.isna(getattr(r, "n_dropped", np.nan)): put(k + ".n_dropped", int(r.n_dropped), "P2/sub_sensitivity.csv")
    for r in imp.itertuples():
        k = f"implant.{r.method}.{int(round(r.implant_frac * 100))}"
        put(k + ".claim_raw", r.claim_rate_raw, "P2/sub_implant.csv"); put(k + ".claim_cal", r.claim_rate_cal, "P2/sub_implant.csv")
        put(f"implant.{r.method}.0.claim_raw", r.placebo_claim_raw, "P2/sub_implant.csv"); put(f"implant.{r.method}.0.claim_cal", r.placebo_claim_cal, "P2/sub_implant.csv")
    for r in prt.itertuples():
        k = f"portfolio.{r.direction}.{r.method}.N{r.N}"
        for f in ("coverage_i", "coverage_ii", "half_median_i_pct", "half_median_ii_pct", "n_portfolios"): put(k + "." + f, getattr(r, f), "P2/sub_portfolio.csv")
        put(k + ".sites", r.sites_used, "P2/sub_portfolio.csv")
    for r in use[use.method == "ASH"].itertuples():
        put(f"usage.{r.direction}.ASH.{r.usage_grp}.n", int(r.n), "P2/sub_usage.csv"); put(f"usage.{r.direction}.ASH.{r.usage_grp}.coverage", r.coverage, "P2/sub_usage.csv")
    for nm, d, src in (("uci_hold", uh, "P2/uci_holdout_yearpairs.csv"), ("uci_explore", ue.assign(contains_2011=lambda t: (t.base_year == 2011) | (t.rep_year == 2011)), "P1/uci_yearpairs.csv")):
        d = d[d.method.isin(["ASH", "NW", "BAY"])]
        for sub_, g0 in (("all12", d), ("no2011", d[~d.contains_2011])):
            for m, g in g0.groupby("method"):
                k = f"{nm}.{sub_}.{m}"
                put(k + ".n", int(g.n.iloc[0]), src); put(k + ".qhat_min", g.qhat_S1.min(), src); put(k + ".qhat_max", g.qhat_S1.max(), src)
                put(k + ".cov_min", g.coverage.min(), src); put(k + ".cov_max", g.coverage.max(), src)
                put(k + ".shift_min", g.common_shift_pct.min() if "common_shift_pct" in g else g.common_shift_kwh_pct.min(), src)
                put(k + ".shift_max", g.common_shift_pct.max() if "common_shift_pct" in g else g.common_shift_kwh_pct.max(), src)
    json.dump(N, open(P2 / "numbers.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    figs(cov, ex, uh, ue); print(len(N), "số")


def figs(cov, ex, uh, ue):
    hold = cov[(cov.set == "holdout_pooled") & cov.method.isin(["ASH", "NW", "BAY"])][["direction", "period_m", "method", "n", "coverage", "wilson_lo", "wilson_hi", "minclaim_median_pct"]].assign(set="giữ kín")
    exp = ex[(ex.screen == "K0") & ex.method.isin(["ASH", "NW", "BAY"])][["direction", "period_m", "method", "n", "coverage", "wilson_lo", "wilson_hi", "minclaim_median_pct"]].assign(set="khám phá")
    d = pd.concat([exp, hold]); d.to_csv(P2 / "fig_coverage_by_period.csv", index=False, float_format="%.4f")
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8), sharey=True)
    for ax, dr in zip(axs, ("forward", "reverse")):
        for i, ((st, m), g) in enumerate(d[d.direction == dr].groupby(["set", "method"])):
            g = g.sort_values("period_m"); off = (i - 2.5) * 0.15
            ax.errorbar(g.period_m + off, g.coverage * 100, yerr=[(g.coverage - g.wilson_lo) * 100, (g.wilson_hi - g.coverage) * 100], marker="o" if st == "giữ kín" else "s",
                        ls="-" if st == "giữ kín" else ":", capsize=2, label=f"{m} · {st}")
        ax.axhline(95, c="k", ls="--", lw=.8); ax.axhline(70, c="r", ls=":", lw=.8); ax.set_xticks([3, 6, 12]); ax.set_title(dr); ax.set_xlabel("kỳ báo cáo (tháng)")
    axs[0].set_ylabel("coverage placebo (%)"); axs[1].legend(fontsize=6); fig.tight_layout(); fig.savefig(P2 / "fig_coverage_by_period.png", dpi=140); plt.close(fig)
    # z
    x = pd.read_csv(P2 / "intervals_holdout.csv"); x = x[x.period_m == 12]; x["z"] = x.c / (x.h / x.q)
    x[["building_id", "direction", "method", "z"]].to_csv(P2 / "fig_z_holdout.csv", index=False, float_format="%.4f")
    fig, axs = plt.subplots(1, 3, figsize=(10, 3), sharey=True); xs = np.linspace(-8, 8, 200)
    from scipy import stats
    for ax, m in zip(axs, ["ASH", "NW", "BAY"]):
        for dr, ls in (("forward", "C0"), ("reverse", "C1")):
            ax.hist(x[(x.method == m) & (x.direction == dr)].z.clip(-15, 15), bins=np.arange(-15, 16, 1.5), density=True, alpha=.45, color=ls, label=dr)
        ax.plot(xs, stats.norm.pdf(xs), "k-", lw=1); ax.set_title(f"{m} (giữ kín, 12 th)", fontsize=9); ax.set_xlabel("z = Ŝ/SE (cắt ±15)")
    axs[0].legend(fontsize=7); fig.tight_layout(); fig.savefig(P2 / "fig_z_holdout.png", dpi=140); plt.close(fig)
    # mức claim được
    fig, ax = plt.subplots(figsize=(5.5, 3.5))
    for (st, dr), g in d[d.method == "ASH"].groupby(["set", "direction"]):
        g = g.sort_values("period_m"); ax.plot(g.period_m, g.minclaim_median_pct, marker="o" if st == "giữ kín" else "s", ls="-" if st == "giữ kín" else ":", label=f"{st} · {dr}")
    ax.set_xticks([3, 6, 12]); ax.set_xlabel("kỳ báo cáo (tháng)"); ax.set_ylabel("mức savings nhỏ nhất claim được\n(trung vị, % tiêu thụ kỳ)"); ax.set_title("ASHRAE-14, q̂ cố định từ khám phá", fontsize=9)
    ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(P2 / "fig_minclaim_by_period.png", dpi=140); plt.close(fig)
    d[d.method == "ASH"].to_csv(P2 / "fig_minclaim_by_period.csv", index=False, float_format="%.4f")
    # q̂ theo cặp năm
    q = pd.concat([ue[ue.method == "ASH"][["base_year", "rep_year", "qhat_S1"]].assign(set="khám phá"), uh[uh.method == "ASH"][["base_year", "rep_year", "qhat_S1"]].assign(set="giữ kín")])
    q["pair"] = q.base_year.astype(str) + "→" + q.rep_year.astype(str); q.to_csv(P2 / "fig_qhat_yearpairs.csv", index=False, float_format="%.4f")
    fig, ax = plt.subplots(figsize=(8, 3.3)); pairs = q.pair.unique()
    for i, (st, g) in enumerate(q.groupby("set")):
        g = g.set_index("pair").reindex(pairs); ax.bar(np.arange(len(pairs)) + (i - .5) * .38, g.qhat_S1, width=.38, label=st)
    ax.set_xticks(range(len(pairs))); ax.set_xticklabels(pairs, rotation=45, fontsize=7); ax.set_ylabel("q̂ (S1, ASH)"); ax.set_title("UCI: hệ số phóng theo cặp năm", fontsize=9)
    ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(P2 / "fig_qhat_yearpairs.png", dpi=140); plt.close(fig)


if __name__ == "__main__":
    main()
