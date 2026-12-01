"""N01 P7 — numbers.tex = p3d_numbers (BDG2, UCI, R2, R3) + macro repl.* cho lần lặp lại GoiEner và EWELD.
Nguồn: R1/numbers_repl.json (nhãn giữ nguyên) và các bảng đã lưu trong R1/ (chỉ xếp lại, không tính mới). Ghi P3/paper/numbers.tex + numbers_lookup.csv."""
import json, pandas as pd
import p1_common as U
import p3_numbers as P
import p3c_numbers as Q
import p3d_numbers as D

R1 = U.ROOT / "R1"; REN = {"cal_provboot_lo": "cov_provboot_lo", "cal_provboot_hi": "cov_provboot_hi"}


def extend7(rows):
    def add(k, v, lab, src, printed=None):
        rows[k] = dict(value=v, source=src, label=lab, **({"printed": printed} if printed is not None else {}))
    js = json.load(open(R1 / "numbers_repl.json", encoding="utf-8"))
    for k, v in js.items():
        last = k.split(".")[-1]; kk = k[: -len(last)] + REN.get(last, last)
        add(kk, v["value"], v["label"], "R1/numbers_repl.json", printed=f"{v['value']:.2f}" if last == "z_abs_median" else None)
    lab_r = "prespecified-descriptive (rearranged)"
    # đếm theo bước lọc (cặp 2018–19) và R-M
    c = pd.read_csv(R1 / "goiener_counts.csv")
    for r in c[c.years == "2018-2019"].itertuples():
        for st in ("n_points", "L2_all_years", "no_self_gen", "with_weather", "final_no_contract_boundary", "provinces_final"):
            add(f"repl.cnt.{r.role}.{r.population}.{st.replace('_', '-')}.count", int(getattr(r, st)), "design", "R1/goiener_counts.csv")
    for r in c[c.years == "2016-2017-2018-2019"].itertuples():
        add(f"repl.cnt.multi.{r.role}.{r.population}.count", int(r.final_no_contract_boundary), "design", "R1/goiener_counts.csv")
    sp = pd.read_csv(R1 / "GOIENER_SPLIT.csv")
    add("repl.cnt.metadata.count", len(sp), "design", "R1/GOIENER_SPLIT.csv"); add("repl.cnt.province.count", int((sp.role != "excluded_no_province").sum()), "design", "R1/GOIENER_SPLIT.csv")
    at = pd.read_csv(R1 / "GOIENER_SPLIT_attempts.csv").iloc[-1]
    add("repl.split.kham-pha.provNR.count", int(at.provinces_NR_kham_pha), "design", "R1/GOIENER_SPLIT_attempts.csv")
    add("repl.split.giu-kin.provNR.count", int(at.provinces_NR_giu_kin), "design", "R1/GOIENER_SPLIT_attempts.csv")
    ws = pd.read_csv(R1 / "goiener_weather_stations.csv"); add("repl.wx.stations.count", int(ws.station.notna().sum()), "design", "R1/goiener_weather_stations.csv")
    # khám phá (exploratory)
    e = pd.read_csv(R1 / "explore" / "explore_summary.csv"); e = e[e.pair == "2018-2019"]
    for r in e.itertuples():
        b = f"repl.explore.{r.population}.{r.direction}.{r.method}"
        add(b + ".n", int(r.n), "exploratory", "R1/explore/explore_summary.csv"); add(b + ".coverage", r.coverage, "exploratory", "R1/explore/explore_summary.csv")
        add(b + ".qhat", r.qhat, "exploratory", "R1/explore/explore_summary.csv")
    qg = pd.read_csv(R1 / "QHAT_FIXED_GOIENER.csv")
    add("repl.RT.learn.n", int(qg[(qg.population == "HH") & (qg.pair == "2017-2018") & (qg.method == "ASH") & (qg.direction == "forward")].n_explore.iloc[0]), "design", "R1/QHAT_FIXED_GOIENER.csv")
    rt = pd.read_csv(R1 / "heldout" / "R-T.csv")
    for r in rt.itertuples():
        add(f"repl.RT.HH.{r.method}.qhat-learn", r.qhat_learn, "prespecified-descriptive", "R1/heldout/R-T.csv", printed="$\\infty$" if r.qhat_learn == float("inf") else None)
    # R-C: cặp 2019→2020 cạnh placebo 2018–19 (1 − coverage, cùng quần thể, xuôi)
    rc = pd.read_csv(R1 / "heldout" / "R-C.csv")
    for r in rc[rc.group.str.startswith("pair")].itertuples():
        b = f"repl.RC.{r.population}.{r.group.split()[1]}.{r.method}"
        add(b + ".excl0.cov", r.share_interval_excl0, "prespecified-descriptive", "R1/heldout/R-C.csv"); add(b + ".n", int(r.n), "prespecified-descriptive", "R1/heldout/R-C.csv")
        add(b + ".savings-median-pct", r.savings_pct_median, "prespecified-descriptive", "R1/heldout/R-C.csv")
    for pop in ("NR", "HH"):
        for m in ("ASH", "NW", "BAY"):
            add(f"repl.RC.{pop}.placebo.{m}.excl0.cov", 1 - js[f"repl.{pop}.forward.12.{m}.coverage"]["value"], lab_r, "R1/numbers_repl.json (1 − coverage)")
    self_n = rc[rc.group.str.startswith("self") & (rc.method == "ASH") & (rc.direction == "forward")]
    add("repl.RC.self.HH.n", int(self_n[self_n.population == "HH"].n.sum()), "prespecified-descriptive", "R1/heldout/R-C.csv")
    # EWELD (descriptive, single city)
    ew = pd.read_csv(R1 / "eweld" / "eweld_coverage.csv")
    for r in ew.itertuples():
        b = f"repl.ew.{r.direction}.{r.method}"; L = "descriptive, single city"
        add(b + ".coverage", r.coverage, L, "R1/eweld/eweld_coverage.csv"); add(b + ".coverage_cal", r.coverage_cal_bdg2, L, "R1/eweld/eweld_coverage.csv")
    add("repl.ew.n", int(ew.n.iloc[0]), "descriptive, single city", "R1/eweld/eweld_coverage.csv"); add("repl.ew.ct2.n", int(ew.n_city_CT2.iloc[0]), "descriptive, single city", "R1/eweld/eweld_coverage.csv")
    add("repl.ew.cov_min", ew.coverage.min(), "descriptive, single city", "R1/eweld/eweld_coverage.csv"); add("repl.ew.cov_max", ew.coverage.max(), "descriptive, single city", "R1/eweld/eweld_coverage.csv")
    add("repl.ew.cal.cov_min", ew.coverage_cal_bdg2.min(), "descriptive, single city", "R1/eweld/eweld_coverage.csv")
    add("repl.ew.cal.cov_max", ew.coverage_cal_bdg2.max(), "descriptive, single city", "R1/eweld/eweld_coverage.csv")
    # dải và số làm tròn cho văn xuôi
    for pop in ("NR", "HH"):
        cv = [js[f"repl.{pop}.{d}.12.{m}.coverage"]["value"] for d in ("forward", "reverse") for m in ("ASH", "NW", "BAY")]
        add(f"repl.{pop}.all.cov_min", min(cv), "confirmatory", "R1/numbers_repl.json"); add(f"repl.{pop}.all.cov_max", max(cv), "confirmatory", "R1/numbers_repl.json")
        add(f"repl.{pop}.all.cov_min.r0", min(cv) * 100, "confirmatory", "R1/numbers_repl.json (rounded)"); add(f"repl.{pop}.all.cov_max.r0", max(cv) * 100, "confirmatory", "R1/numbers_repl.json (rounded)")
        wh = [js[f"repl.{pop}.{d}.12.{m}.wilson_hi"]["value"] for d in ("forward", "reverse") for m in ("ASH", "NW", "BAY")]
        add(f"repl.{pop}.all.wilson_hi_max", max(wh), "confirmatory", "R1/numbers_repl.json"); rows[f"repl.{pop}.all.max.wilson_hi"] = rows.pop(f"repl.{pop}.all.wilson_hi_max")
        for d in ("forward", "reverse"):
            for kk in ("minclaim_median_pct", "coverage_cal"):
                v = js[f"repl.{pop}.{d}.12.ASH.{kk}"]["value"]; add(f"repl.{pop}.{d}.12.ASH.{kk}.r0", v * (100 if kk == "coverage_cal" else 1), "confirmatory", "R1/numbers_repl.json (rounded)")
    lo, hi = rows["r2.loso.all.cov_min"]["value"] * 100, rows["r2.loso.all.cov_max"]["value"] * 100
    assert round(lo) == round(hi), "LOSO: hai đầu làm tròn khác nhau, phải giữ khoảng"
    add("r2.loso.all.cov.r0", lo, "exploratory, post-review", "P3/explore_r2/loso.csv (rounded, single value: both ends round equal)")
    rows["repl.prereg2.sha256.a"] = dict(value="509ebd3073f1c8f2ff911172075a70c0", source="prereg/PREREG2_N01.sha256", label="design", printed="509ebd3073f1c8f2ff911172075a70c0")
    rows["repl.prereg2.sha256.b"] = dict(value="16403ddab5cbf3fcd6839b4223d32281", source="prereg/PREREG2_N01.sha256", label="design", printed="16403ddab5cbf3fcd6839b4223d32281")
    rows["repl.prereg2.commit"] = dict(value="9ee716c", source="git (tag prereg2)", label="design", printed="9ee716c")
    sha = (U.ROOT / "prereg" / "PREREG2_N01.sha256").read_text(encoding="utf-8").split()
    assert sha[0] == "509ebd3073f1c8f2ff911172075a70c016403ddab5cbf3fcd6839b4223d32281"
    return rows


def main():
    rows = extend7(D.extend3(Q.extend(P.load())))
    lines = ["% Sinh tự động bởi code/p7_numbers.py (p3d_numbers + R1/ lặp lại GoiEner, EWELD). KHÔNG SỬA TAY.", "\\makeatletter",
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
