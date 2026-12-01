"""N01 P3 Việc 2 — numbers.json (+ số khám phá có nguồn + hằng số tài liệu + bảng hậu nghiệm 11 site) → P3/paper/numbers.tex
Macro: \\nm{khoa} trả chuỗi đã định dạng. Bảng tra: P3/paper/numbers_lookup.csv (khoá, giá trị gốc, chuỗi in, file nguồn, nhãn)."""
import json, re, numpy as np, pandas as pd
import p1_common as U

R = U.ROOT; P3 = R / "P3"; PAPER = P3 / "paper"
FRAC_SUFFIX = ("coverage", "wilson_lo", "wilson_hi", "boot_lo", "boot_hi", "false_claim", "coverage_cal", "cal_wilson_lo", "cal_wilson_hi",
               "miss_upper_lt0", "claim_raw", "claim_cal", "coverage_i", "coverage_ii", "cov_min", "cov_max", "frac")
INT_SUFFIX = ("n", "kept", "candidates", "n_dropped", "n_portfolios", "count")


def load():
    N = json.load(open(R / "P2" / "numbers.json", encoding="utf-8"))
    rows = {k: dict(value=v["value"], source=v["source"], label="confirmatory" if k.startswith(("hold", "H.", "sens.", "implant.", "portfolio.", "usage.", "uci_hold", "filter.")) else "exploratory") for k, v in N.items()}
    def add(k, v, src, lab): rows[k] = dict(value=v, source=src, label=lab)
    # khám phá bổ sung (P1)
    g1 = U.read_csv(U.P1 / "g1_coverage.csv"); g = g1[(g1.version == "raw") & (g1.rule == "L2") & (g1.period_m == 12)]
    for r in g.itertuples():
        add(f"explore.{r.direction}.12.{r.method}.miss_upper_lt0", r.miss_upper_lt0, "P1/g1_coverage.csv", "exploratory")
    g12 = g1[(g1.period_m == 12) & g1.method.isin(["ASH", "NW", "BAY"])]
    add("explore.g1.maxcov.coverage", g12.coverage.max(), "P1/g1_coverage.csv", "exploratory")
    add("explore.g1.mincov.coverage", g12.coverage.min(), "P1/g1_coverage.csv", "exploratory")
    fc = U.read_csv(U.P1 / "g1_filter_counts.csv"); f = fc[(fc.version == "raw") & (fc.rule == "L2") & (fc.site_id == "ALL")].iloc[0]
    add("explore.filter.candidates", int(f.n_missing_le5pct), "P1/g1_filter_counts.csv", "exploratory")
    add("explore.filter.kept", int(f.n_kept), "P1/g1_filter_counts.csv", "exploratory")
    sp = pd.read_csv(U.P1 / "UCI_SPLIT_N01.csv")
    add("uci.split.khampha.n", int((sp.role == "kham_pha").sum()), "P1/UCI_SPLIT_N01.csv", "design")
    add("uci.split.giukin.n", int((sp.role == "giu_kin").sum()), "P1/UCI_SPLIT_N01.csv", "design")
    add("uci.split.total.n", int(len(sp)), "P1/UCI_SPLIT_N01.csv", "design")
    ss = pd.read_csv(R / "P0" / "SITE_SPLIT_N01.csv")
    add("bdg2.sites.total.n", int(len(ss)), "P0/SITE_SPLIT_N01.csv", "design"); add("bdg2.sites.explore.n", int((ss.role == "kham_pha").sum()), "P0/SITE_SPLIT_N01.csv", "design")
    add("bdg2.meters.total.n", int(ss.n_elec_meters.sum()), "P0/SITE_SPLIT_N01.csv", "design")
    ux = json.load(open(R / "P2" / "explore_uci2011_summary.json", encoding="utf-8"))
    add("uci2011.ratio.2011over2012", ux["active_median_ratio_2011_2012"], "P2/explore_uci2011_summary.json", "exploratory")
    # hằng số tài liệu (trích, không phải dữ liệu của bài)
    for k, v, src in (("lit.touzani.n", 69, "Touzani 2019 p.11"), ("lit.touzani.uicf.frac", 0.71, "Touzani 2019 p.14 (≈71 %)"),
                      ("lit.touzani.cv.frac", 0.637, "Touzani 2019 Table A-7"), ("lit.gondian.n", 3000, "Gondian 2026 p.15"),
                      ("lit.gondian.icp.frac", 0.95, "Gondian 2026 p.17 (≈95 %)")):
        add(k, v, src, "literature")
    add("lit.zou.n", 639, "Zou et al. 2026 abstract (OpenAlex)", "literature")
    z = U.read_csv(U.P1 / "e2_zscale.csv"); z = z[(z.version == "raw") & (z.rule == "L2") & (z.period_m == 12)]
    add("explore.zscale.min.ratio", z.scale_vs_nominal.min(), "P1/e2_zscale.csv", "exploratory")
    add("explore.zscale.max.ratio", z.scale_vs_nominal.max(), "P1/e2_zscale.csv", "exploratory")
    uh = pd.read_csv(R / "P2" / "uci_holdout_yearpairs.csv"); ua = uh[uh.method == "ASH"]
    add("uci-hold.all12.ASH.qhat-maxmin.ratio", ua.qhat_S1.max() / ua.qhat_S1.min(), "P2/uci_holdout_yearpairs.csv", "descriptive")
    # bảng hậu nghiệm 11 site
    e = pd.read_csv(U.D / "p1_intervals_raw_L2.csv"); h = pd.read_csv(R / "P2" / "intervals_holdout.csv")
    e = e[(e.period_m == 12) & e.method.isin(["ASH", "NW", "BAY"])].assign(set="exploration"); h = h[(h.period_m == 12)].assign(set="held-out")
    x = pd.concat([e[["building_id", "site_id", "direction", "method", "contains0", "set"]], h[["building_id", "site_id", "direction", "method", "contains0", "set"]]])
    rows_t = []
    for (st, site, dr, m), gg in x.groupby(["set", "site_id", "direction", "method"]):
        k = int(gg.contains0.sum()); n = len(gg); lo, hi = U.wilson(k, n)
        rows_t.append(dict(set=st, site_id=site, direction=dr, method=m, n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi))
        add(f"posthoc.{site}.{dr}.{m}.coverage", k / n, "P3/table_sites_posthoc.csv", "descriptive post hoc"); add(f"posthoc.{site}.{dr}.{m}.n", n, "P3/table_sites_posthoc.csv", "descriptive post hoc")
    t = pd.DataFrame(rows_t); t.to_csv(P3 / "table_sites_posthoc.csv", index=False, float_format="%.5f")
    w = t.groupby(["direction", "method"]).coverage
    for (dr, m), s in w:
        add(f"posthoc.range.{dr}.{m}.cov_min", s.min(), "P3/table_sites_posthoc.csv", "descriptive post hoc")
        add(f"posthoc.range.{dr}.{m}.cov_max", s.max(), "P3/table_sites_posthoc.csv", "descriptive post hoc")
    add("posthoc.allsites.cov_max", t.coverage.max(), "P3/table_sites_posthoc.csv", "descriptive post hoc")
    add("posthoc.allsites.cov_min", t.coverage.min(), "P3/table_sites_posthoc.csv", "descriptive post hoc")
    add("posthoc.sites_below70.count", int((t.wilson_hi < 0.70).sum()), "P3/table_sites_posthoc.csv", "descriptive post hoc")
    add("posthoc.cells.count", int(len(t)), "P3/table_sites_posthoc.csv", "descriptive post hoc")
    # P3b: lag Newey–West ở bước 0 (khám phá, 64 toà, chiều xuôi) — đọc từ s0/coverage_summary.csv
    s0 = pd.read_csv(R / "s0" / "coverage_summary.csv")
    s0 = s0[(s0.set == "main") & (s0.variant == "main") & (s0.period_m == 12)]
    for sub in ("L4", "L10", "L30"):
        r = s0[(s0.method == "NW") & (s0["sub"] == sub)].iloc[0]
        add(f"s0.NW.{sub}.12.coverage", r.coverage, "s0/coverage_summary.csv", "exploratory (step 0)")
        add(f"s0.NW.{sub}.12.wilson_hi", r.cov_wilson_hi, "s0/coverage_summary.csv", "exploratory (step 0)")
    add("s0.NW.L4.12.n", int(s0[(s0.method == "NW") & (s0["sub"] == "L4")].n.iloc[0]), "s0/coverage_summary.csv", "exploratory (step 0)")
    # P3b: số làm tròn cho văn xuôi (bảng giữ số đủ chữ số); khoá *.r0 in số nguyên
    for k in ("hold.reverse.12.NW.coverage", "hold.forward.12.ASH.coverage", "hold.reverse.12.ASH.coverage_cal",
              "hold.forward.12.ASH.coverage_cal", "implant.ASH.20.claim_cal", "implant.ASH.10.claim_cal", "implant.ASH.10.claim_raw", "implant.ASH.0.claim_raw"):
        add(k + ".r0", rows[k]["value"] * 100, rows[k]["source"] + " (rounded)", rows[k]["label"] + ", rounded")
    for k in ("hold.reverse.12.ASH.minclaim_median_pct", "hold.forward.12.ASH.minclaim_median_pct", "uci_hold.all12.ASH.qhat_min", "uci_hold.all12.ASH.qhat_max",
              "portfolio.forward.ASH.N20.half_median_ii_pct", "portfolio.reverse.ASH.N20.half_median_ii_pct"):
        add(k + ".r0", rows[k]["value"], rows[k]["source"] + " (rounded)", rows[k]["label"] + ", rounded")
    # P3b: ví dụ làm việc (§5) — chỉ số học trên số đã có; savings giả định 10 %
    cv = pd.read_csv(R / "P2" / "coverage_holdout.csv"); cv = cv[(cv.set == "holdout_pooled") & (cv.period_m == 12) & (cv.method == "ASH")]
    S = 10.0
    for r in cv.itertuples():
        hn = r.width_median_pct / 2; hc = r.minclaim_median_pct
        src = "P2/coverage_holdout.csv (width_median_pct/2, minclaim_median_pct; 10 % assumed)"
        add(f"ex.{r.direction}.half-nominal.r0", hn, src, "derived (worked example)")
        add(f"ex.{r.direction}.nominal-lo.r0", S - hn, src, "derived (worked example)"); add(f"ex.{r.direction}.nominal-hi.r0", S + hn, src, "derived (worked example)")
        add(f"ex.{r.direction}.cal-lo.r0", S - hc, src, "derived (worked example)"); add(f"ex.{r.direction}.cal-hi.r0", S + hc, src, "derived (worked example)")
    for dr in ("forward", "reverse"):
        h20 = rows[f"portfolio.{dr}.ASH.N20.half_median_ii_pct"]["value"]
        add(f"ex.{dr}.pf20-lo.r0", S - h20, "P2/sub_portfolio.csv (10 % assumed)", "derived (worked example)")
        add(f"ex.{dr}.pf20-hi.r0", S + h20, "P2/sub_portfolio.csv (10 % assumed)", "derived (worked example)")
    add("ex.savings.assumed.r0", S, "assumption of the worked example", "derived (worked example)")
    return rows


def fmt(k, v):
    if isinstance(v, bool): return "yes" if v else "no"
    if isinstance(v, str): return v
    if k.endswith(".r0"): return f"{v:.0f}".replace("-", "$-$") if round(v) < 0 else f"{abs(v):.0f}" if round(v) == 0 else f"{v:.0f}"
    last = k.split(".")[-1]
    neg = lambda s: s.replace("-", "$-$") if s.startswith("-") else s
    if k.startswith("H.") and last in ("value", "ci_lo", "ci_hi"):
        hyp = k.split(".")[1]
        if hyp in ("H1", "H3"): return f"{v * 100:.1f}"
        if hyp == "H3b": return f"{v:.1f}"
        return neg(f"{v:.2f}")
    if last in INT_SUFFIX or last.endswith("_n") or (isinstance(v, int) and not isinstance(v, bool)): return f"{int(round(v))}"
    if k.endswith(".ratio") and ("zscale" in k or "maxmin" in k): return f"{v:.1f}"
    if last.startswith("qhat") or last.startswith("coef") or "ratio" in k: return f"{v:.2f}"
    if k.startswith("lit.") and last == "frac": return f"{v * 100:.0f}" if abs(v * 100 - round(v * 100)) < 1e-9 else f"{v * 100:.1f}"
    if last in FRAC_SUFFIX or last.startswith("cov"): return f"{v * 100:.1f}"
    return neg(f"{v:.1f}")


def main():
    rows = load(); lines = ["% Sinh tự động bởi code/p3_numbers.py từ P2/numbers.json (+ nguồn ghi trong numbers_lookup.csv). KHÔNG SỬA TAY.",
                            "\\makeatletter", "\\newcommand{\\nm}[1]{\\@ifundefined{nm@#1}{\\textbf{??#1??}}{\\csname nm@#1\\endcsname}}"]
    look = []
    for k in sorted(rows):
        s = fmt(k, rows[k]["value"]); kk = k.replace("_", "-")
        lines.append(f"\\expandafter\\def\\csname nm@{kk}\\endcsname{{{s}}}")
        look.append(dict(macro_key=kk, json_key=k, value=rows[k]["value"], printed=s, source=rows[k]["source"], label=rows[k]["label"]))
    lines.append("\\makeatother")
    (PAPER / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    pd.DataFrame(look).to_csv(PAPER / "numbers_lookup.csv", index=False)
    print(len(look), "macro")


if __name__ == "__main__":
    main()
