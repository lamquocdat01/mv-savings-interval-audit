"""N01 P3c — numbers.tex = p3_numbers (P2/numbers.json + P3/P3b) + macro mới:
  r2.*   : P3/explore_r2/*.csv (exploratory, post-review; chỉ tập khám phá)
  hold.* : xếp lại bảng dẫn xuất đã lưu (P2/intervals_holdout.csv, P2/sub_implant.csv) — không tính trên chuỗi giữ kín
  prereg.*, retain.* : thiết kế
Ghi P3/paper/numbers.tex + numbers_lookup.csv."""
import numpy as np, pandas as pd
import p1_common as U
import p3_numbers as P

R = U.ROOT; X = R / "P3" / "explore_r2"; LAB = "exploratory, post-review"


def rd(name): return pd.read_csv(X / name, skiprows=1)


def extend(rows):
    def add(k, v, src, lab=LAB, printed=None):
        rows[k] = dict(value=v, source=src, label=lab, **({"printed": printed} if printed is not None else {}))
    # 1 LOSO
    t = rd("loso.csv")
    for r in t[t.site_id == "POOLED"].itertuples():
        b = f"r2.loso.{r.method}.{r.direction}"
        add(b + ".coverage_cal", r.coverage_cal, "P3/explore_r2/loso.csv"); add(b + ".cal_wilson_lo", r.cal_wilson_lo, "P3/explore_r2/loso.csv")
        add(b + ".cal_wilson_hi", r.cal_wilson_hi, "P3/explore_r2/loso.csv"); add(b + ".cov_sitemin", r.site_cov_cal_min, "P3/explore_r2/loso.csv")
        add(b + ".cov_sitemax", r.site_cov_cal_max, "P3/explore_r2/loso.csv"); add(b + ".minclaim_median_pct", r.minclaim_median_pct, "P3/explore_r2/loso.csv")
        add(b + ".below90.count", int(r.n_sites_cal_below90), "P3/explore_r2/loso.csv")
    p = t[t.site_id == "POOLED"]
    add("r2.loso.all.cov_min", p.coverage_cal.min(), "P3/explore_r2/loso.csv"); add("r2.loso.all.cov_max", p.coverage_cal.max(), "P3/explore_r2/loso.csv")
    add("r2.loso.all.cov_sitemin", p.site_cov_cal_min.min(), "P3/explore_r2/loso.csv")
    add("r2.loso.ASH.minclaim_min_pct", p[p.method == "ASH"].minclaim_median_pct.min(), "P3/explore_r2/loso.csv")
    add("r2.loso.ASH.minclaim_max_pct", p[p.method == "ASH"].minclaim_median_pct.max(), "P3/explore_r2/loso.csv")
    # 2 q̂ cluster bootstrap
    q = rd("qhat_cluster.csv")
    for r in q[q.level == "pooled"].itertuples():
        b = f"r2.qclu.{r.method}.{r.direction}"; add(b + ".qhat", r.qhat, "P3/explore_r2/qhat_cluster.csv"); add(b + ".qhat_lo", r.boot_lo, "P3/explore_r2/qhat_cluster.csv")
        add(b + ".qhat_hi", r.boot_hi, "P3/explore_r2/qhat_cluster.csv")
        s = q[(q.level == "site") & (q.method == r.method) & (q.direction == r.direction) & np.isfinite(q.qhat)]
        add(b + ".qhat_sitemin", s.qhat.min(), "P3/explore_r2/qhat_cluster.csv"); add(b + ".qhat_sitemax", s.qhat.max(), "P3/explore_r2/qhat_cluster.csv")
    s = q[(q.level == "site") & (q.method == "ASH") & np.isfinite(q.qhat)]
    add("r2.qclu.ASH.both.qhat_sitemin", s.qhat.min(), "P3/explore_r2/qhat_cluster.csv"); add("r2.qclu.ASH.both.qhat_sitemax", s.qhat.max(), "P3/explore_r2/qhat_cluster.csv")
    # 3 NW lags
    n = rd("nw_lags.csv")
    for r in n.itertuples():
        add(f"r2.nw.{r.direction}.L{r.lag}.coverage", r.coverage, "P3/explore_r2/nw_lags.csv"); add(f"r2.nw.{r.direction}.L{r.lag}.wilson_hi", r.wilson_hi, "P3/explore_r2/nw_lags.csv")
    add("r2.nw.max.coverage", n.coverage.max(), "P3/explore_r2/nw_lags.csv"); add("r2.nw.max.wilson_hi", n.wilson_hi.max(), "P3/explore_r2/nw_lags.csv")
    add("r2.nw.n", int(n.n.iloc[0]), "P3/explore_r2/nw_lags.csv")
    # 4 within-year
    w = rd("within_year.csv")
    for r in w.itertuples():
        add(f"r2.wy.{r.design}.{r.base_year}.{r.method}.coverage", r.coverage, "P3/explore_r2/within_year.csv")
    for d in ("within", "between_OND", "between_JFM_P1"):
        g = w[w.design == d]; add(f"r2.wy.{d}.range.cov_min", g.coverage.min(), "P3/explore_r2/within_year.csv"); add(f"r2.wy.{d}.range.cov_max", g.coverage.max(), "P3/explore_r2/within_year.csv")
    # 5 variance decomposition
    v = rd("var_decomp.csv"); a = v[(v.part == "anova") & (v.variable.isin(["z", "z_trim50"]))]
    add("r2.icc.z.max", a.icc.max(), "P3/explore_r2/var_decomp.csv", printed=f"{a.icc.max():.3f}")
    a2 = v[(v.part == "anova") & (v.variable == "savings_pct")]; add("r2.icc.sav.max", a2.icc.max(), "P3/explore_r2/var_decomp.csv", printed=f"{a2.icc.max():.3f}")
    zp = v[v.part == "z_by_period"]
    for (m, dr), g in zp.groupby(["method", "direction"]):
        g = g.set_index("period_m").z_abs_median
        add(f"r2.zg.{m}.{dr}.z3", g[3], "P3/explore_r2/var_decomp.csv", printed=f"{g[3]:.2f}"); add(f"r2.zg.{m}.{dr}.z12", g[12], "P3/explore_r2/var_decomp.csv", printed=f"{g[12]:.2f}")
        add(f"r2.zg.{m}.{dr}.growth", g[12] / g[3], "P3/explore_r2/var_decomp.csv", printed=f"{g[12] / g[3]:.2f}")
    gr = [rows[k]["value"] for k in rows if k.startswith("r2.zg.") and k.endswith(".growth")]
    add("r2.zg.growth_min", min(gr), "P3/explore_r2/var_decomp.csv", printed=f"{min(gr):.2f}"); add("r2.zg.growth_max", max(gr), "P3/explore_r2/var_decomp.csv", printed=f"{max(gr):.2f}")
    # 6 mild screens (ASH)
    s6 = rd("screen_mild.csv")
    for r in s6[s6.method == "ASH"].itertuples():
        b = f"r2.scr.T{r.threshold_pct}.{r.direction}"; add(b + ".n_dropped", int(r.n_dropped), "P3/explore_r2/screen_mild.csv")
        add(b + ".coverage", r.coverage, "P3/explore_r2/screen_mild.csv"); add(b + ".minclaim_median_pct", r.minclaim_median_pct, "P3/explore_r2/screen_mild.csv")
    # 7 fit strata
    f = rd("fit_strata.csv")
    for r in f[(f.part == "distribution") & (f.variable == "cv_rmse_pct")].itertuples():
        b = f"r2.fit.cv.{r.direction}"; add(b + ".median_pct", r.median, "P3/explore_r2/fit_strata.csv"); add(b + ".q25_pct", r.q25, "P3/explore_r2/fit_strata.csv"); add(b + ".q75_pct", r.q75, "P3/explore_r2/fit_strata.csv")
    nm = f[(f.part == "distribution") & (f.variable == "nmbe_pct")]
    add("r2.fit.nmbe.absmax_pct", max(nm["min"].abs().max(), nm["max"].abs().max()), "P3/explore_r2/fit_strata.csv", printed="0.0")
    c = f[f.part == "coverage"]
    for r in c[c.method == "ASH"].itertuples():
        tag = r.stratum.replace("cv_quartile=", "cvq").replace("g14_monthly=True", "g14m-pass").replace("g14_monthly=False", "g14m-fail").replace("g14_hourly=True", "g14h-pass").replace("g14_hourly=False", "g14h-fail")
        add(f"r2.fit.{r.direction}.{tag}.coverage", r.coverage, "P3/explore_r2/fit_strata.csv"); add(f"r2.fit.{r.direction}.{tag}.n", int(r.n), "P3/explore_r2/fit_strata.csv")
    # 8 UCI
    u = rd("uci_pairs.csv"); rg = u[u.summary == "range"]
    for r in rg.itertuples():
        h = "explore" if r.half == "exploration" else "hold"; ad = "adj" if r.adjacent in (True, "True") else "nonadj"
        add(f"r2.uci.{h}.{ad}.qhat_min", r.qhat_min, "P3/explore_r2/uci_pairs.csv", lab=LAB if h == "explore" else "held-out descriptive (rearranged)")
        add(f"r2.uci.{h}.{ad}.qhat_max", r.qhat_max, "P3/explore_r2/uci_pairs.csv", lab=LAB if h == "explore" else "held-out descriptive (rearranged)")
        add(f"r2.uci.{h}.{ad}.maxmin.ratio", r.ratio, "P3/explore_r2/uci_pairs.csv", lab=LAB if h == "explore" else "held-out descriptive (rearranged)")
    sp = u[u.summary == "spearman_explore_vs_heldout"].iloc[0]
    add("r2.uci.spearman.rho", sp.rho, "P3/explore_r2/uci_pairs.csv", printed=f"{sp.rho:.2f}"); add("r2.uci.spearman.p", sp.p_value, "P3/explore_r2/uci_pairs.csv", printed=f"{sp.p_value:.3f}")
    pe = u[(u.summary == "pair") & (u.half == "exploration")]
    add("r2.uci.explore.bootwidth.ratio_max", (pe.boot_hi / pe.boot_lo).max(), "P3/explore_r2/uci_pairs.csv", printed=f"{(pe.boot_hi / pe.boot_lo).max():.1f}")
    # 9 raw vs cleaned
    rc = rd("raw_vs_cleaned.csv")
    add("r2.rawcl.buildings_before.count", int((rc.hours_diff_before_L2 > 0).sum()), "P3/explore_r2/raw_vs_cleaned.csv")
    add("r2.rawcl.hours_before.count", int(rc.hours_diff_before_L2.sum()), "P3/explore_r2/raw_vs_cleaned.csv", printed=f"{int(rc.hours_diff_before_L2.sum()):,}".replace(",", "{,}"))
    add("r2.rawcl.hours_after.count", int(rc.hours_diff_after_L2.sum()), "P3/explore_r2/raw_vs_cleaned.csv")
    add("r2.rawcl.n", len(rc), "P3/explore_r2/raw_vs_cleaned.csv")
    # held-out: xếp lại bảng đã lưu
    ih = pd.read_csv(R / "P2" / "intervals_holdout.csv"); ih = ih[(ih.period_m == 12) & (ih.method == "ASH") & (ih.variant == "main")]
    for dr, g in ih.groupby("direction"):
        add(f"hold.{dr}.12.ASH.minclaim_q25_pct", g.minclaim_pct.quantile(.25), "P2/intervals_holdout.csv (rearranged)", "held-out descriptive")
        add(f"hold.{dr}.12.ASH.minclaim_q75_pct", g.minclaim_pct.quantile(.75), "P2/intervals_holdout.csv (rearranged)", "held-out descriptive")
        add(f"hold.{dr}.12.ASH.minclaim_q25_pct.r0", g.minclaim_pct.quantile(.25), "P2/intervals_holdout.csv (rearranged)", "held-out descriptive")
        add(f"hold.{dr}.12.ASH.minclaim_q75_pct.r0", g.minclaim_pct.quantile(.75), "P2/intervals_holdout.csv (rearranged)", "held-out descriptive")
        add(f"hold.{dr}.12.ASH.minclaim_below10.count", int((g.minclaim_pct < 10).sum()), "P2/intervals_holdout.csv (rearranged)", "held-out descriptive")
    imp = pd.read_csv(R / "P2" / "sub_implant.csv"); imp = imp[imp.method == "ASH"]
    for r in imp.itertuples():
        lv = int(round(r.implant_frac * 100)); k = int(round(r.claim_rate_cal * r.n)); lo, hi = U.wilson(k, r.n)
        add(f"implant.ASH.{lv}.claim_cal.k.count", k, "P2/sub_implant.csv (k = rate × n)", "confirmatory, secondary"); add(f"implant.ASH.{lv}.claim_cal.wilson_lo", lo, "P2/sub_implant.csv", "confirmatory, secondary")
        add(f"implant.ASH.{lv}.claim_cal.wilson_hi", hi, "P2/sub_implant.csv", "confirmatory, secondary")
    r0 = imp.iloc[0]; k0 = int(round(r0.placebo_claim_raw * r0.n)); lo, hi = U.wilson(k0, r0.n)
    add("implant.ASH.0.claim_raw.k.count", k0, "P2/sub_implant.csv", "held-out descriptive"); add("implant.ASH.0.claim_raw.wilson_lo", lo, "P2/sub_implant.csv", "held-out descriptive")
    add("implant.ASH.0.claim_raw.wilson_hi", hi, "P2/sub_implant.csv", "held-out descriptive"); add("implant.ASH.n", int(r0.n), "P2/sub_implant.csv", "held-out descriptive")
    # n/N cho H3 và số toà bị sàng (xếp lại số đã có)
    for dr in ("forward", "reverse"):
        n_ = rows[f"hold.{dr}.12.ASH.n"]["value"]
        add(f"hold.{dr}.12.ASH.coverage_cal.k.count", int(round(rows[f"hold.{dr}.12.ASH.coverage_cal"]["value"] * n_)), "P2/coverage_holdout.csv (k = coverage × n)", "confirmatory")
        for lv in ("K30", "K50"):
            add(f"sens.{lv}.{dr}.ASH.n_dropped", int(n_ - rows[f"sens.{lv}.{dr}.ASH.n"]["value"]), "P2/sub_sensitivity.csv (114 − n)", "confirmatory, secondary")
    # số làm tròn cho văn xuôi
    for k, v in (("r2.nw.max.coverage.r0", rows["r2.nw.max.coverage"]["value"] * 100), ("r2.wy.within.range.cov_min.r0", rows["r2.wy.within.range.cov_min"]["value"] * 100),
                 ("r2.wy.within.range.cov_max.r0", rows["r2.wy.within.range.cov_max"]["value"] * 100),
                 ("r2.loso.all.cov_min.r0", rows["r2.loso.all.cov_min"]["value"] * 100), ("r2.loso.all.cov_max.r0", rows["r2.loso.all.cov_max"]["value"] * 100),
                 ("r2.scr.T5.both.coverage.r0", max(rows["r2.scr.T5.forward.coverage"]["value"], rows["r2.scr.T5.reverse.coverage"]["value"]) * 100)):
        add(k, v, rows[k.rsplit(".r0", 1)[0].replace(".both", ".forward")]["source"] + " (rounded)")
    # thiết kế
    ex_k, ex_c = rows["explore.filter.kept"]["value"], rows["explore.filter.candidates"]["value"]
    ho_k, ho_c = rows["filter.main.ALL.kept"]["value"], rows["filter.main.ALL.candidates"]["value"]
    add("retain.explore.frac", ex_k / ex_c, "P1/g1_filter_counts.csv", "design"); add("retain.hold.frac", ho_k / ho_c, "P2/filter_counts.csv", "design")
    sha = open(R / "prereg" / "PREREG_N01.sha256", encoding="utf-8").read().split()
    add("prereg.sha256.a", sha[0][:32], "prereg/PREREG_N01.sha256", "design", printed=sha[0][:32]); add("prereg.sha256.b", sha[0][32:], "prereg/PREREG_N01.sha256", "design", printed=sha[0][32:])
    add("prereg.time", sha[-1], "prereg/PREREG_N01.sha256", "design", printed="30 November 2026, 21:16:11 (UTC+7)")
    return rows


def main():
    rows = extend(P.load())
    lines = ["% Sinh tự động bởi code/p3c_numbers.py (p3_numbers + P3/explore_r2 + bảng dẫn xuất đã lưu). KHÔNG SỬA TAY.", "\\makeatletter",
             "\\newcommand{\\nm}[1]{\\@ifundefined{nm@#1}{\\textbf{??#1??}}{\\csname nm@#1\\endcsname}}"]
    look = []
    for k in sorted(rows):
        s = rows[k].get("printed") or P.fmt(k, rows[k]["value"]); kk = k.replace("_", "-")
        lines.append(f"\\expandafter\\def\\csname nm@{kk}\\endcsname{{{s}}}")
        look.append(dict(macro_key=kk, json_key=k, value=rows[k]["value"], printed=s, source=rows[k]["source"], label=rows[k]["label"]))
    lines.append("\\makeatother")
    (P.PAPER / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    pd.DataFrame(look).to_csv(P.PAPER / "numbers_lookup.csv", index=False); print(len(look), "macro")


if __name__ == "__main__":
    main()
