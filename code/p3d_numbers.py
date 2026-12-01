"""N01 P3d — numbers.tex = p3c_numbers (P2 + P3b + explore_r2 + bảng dẫn xuất đã lưu) + macro md.* từ P3/explore_r3/model_sens.csv
(exploratory, post-review second round; chỉ tập khám phá). Ghi P3/paper/numbers.tex + numbers_lookup.csv."""
import pandas as pd
import p1_common as U
import p3_numbers as P
import p3c_numbers as Q

X3 = U.ROOT / "P3" / "explore_r3"; LAB3 = "exploratory, post-review (second round)"; SRC = "P3/explore_r3/model_sens.csv"
TAG = {"M0": "M0", "M-CAL": "MCAL", "M-TOWT-h": "TOWTh", "M-TOWT-d": "TOWTd"}


def extend3(rows):
    def add(k, v, printed=None, src=SRC):
        rows[k] = dict(value=v, source=src, label=LAB3, **({"printed": printed} if printed is not None else {}))
    t = pd.read_csv(X3 / "model_sens.csv", skiprows=1)
    for r in t.itertuples():
        b = f"md.{TAG[r.model]}.{r.method}.{r.direction}"
        if r.period_m != 12:
            add(f"{b}.p{r.period_m}.coverage", r.coverage); continue
        add(b + ".n", int(r.n)); add(b + ".coverage", r.coverage); add(b + ".wilson_lo", r.wilson_lo); add(b + ".wilson_hi", r.wilson_hi)
        add(b + ".false_claim", r.false_claim); add(b + ".z_abs_median", r.z_abs_median, printed=f"{r.z_abs_median:.2f}")
        add(b + ".cv_median_pct", r.cv_median_pct); add(b + ".cv_daily_median_pct", r.cv_daily_median_pct)
        add(b + ".qhat", r.qhat_pooled); add(b + ".coverage_cal", r.loso_coverage_cal)
        add(b + ".cal_wilson_lo", r.loso_wilson_lo); add(b + ".cal_wilson_hi", r.loso_wilson_hi)
        add(b + ".cov_sitemin", r.loso_site_min); add(b + ".cov_sitemax", r.loso_site_max)
        add(b + ".minclaim_median_pct", r.minclaim_loso_median_pct); add(b + ".minclaim_q25_pct", r.minclaim_loso_q25_pct)
        add(b + ".minclaim_q75_pct", r.minclaim_loso_q75_pct); add(b + ".minclaim_pooled_median_pct", r.minclaim_pooled_median_pct)
        add(b + ".n_errors", int(r.n_errors))
    a = t[t.period_m == 12]; alt = a[a.model != "M0"]
    add("md.alt.coverage_min", alt.coverage.min()); add("md.alt.coverage_max", alt.coverage.max())
    add("md.alt.coverage_min.r0", alt.coverage.min() * 100); add("md.alt.coverage_max.r0", alt.coverage.max() * 100)
    add("md.alt.max.wilson_hi", alt.wilson_hi.max())
    add("md.alt.coverage_cal_min", alt.loso_coverage_cal.min()); add("md.alt.coverage_cal_max", alt.loso_coverage_cal.max())
    add("md.alt.minclaim_min_pct", alt.minclaim_loso_median_pct.min()); add("md.alt.minclaim_max_pct", alt.minclaim_loso_median_pct.max())
    add("md.alt.minclaim_min_pct.r0", alt.minclaim_loso_median_pct.min()); add("md.alt.minclaim_max_pct.r0", alt.minclaim_loso_median_pct.max())
    m0 = a[a.model == "M0"]
    add("md.M0.minclaim_min_pct", m0.minclaim_loso_median_pct.min()); add("md.M0.minclaim_max_pct", m0.minclaim_loso_median_pct.max())
    add("md.M0.coverage_min", m0.coverage.min()); add("md.M0.coverage_max", m0.coverage.max())
    w = pd.read_csv(X3 / "model_sens_width.csv", skiprows=1)
    for r in w.itertuples():
        add(f"md.{TAG[r.model]}.ASH.{r.direction}.abs_savings_median_pct", r.abs_savings_pct, src="P3/explore_r3/model_sens_width.csv")
        add(f"md.{TAG[r.model]}.ASH.{r.direction}.half_width_median_pct", r.half_width_pct, src="P3/explore_r3/model_sens_width.csv")
    sha = (X3 / "EXPLORE_R3_NOTE_prerun.sha256").read_text(encoding="utf-8").split()
    add("md.note.sha8", sha[0][:8], printed=sha[0][:8], src="P3/explore_r3/EXPLORE_R3_NOTE_prerun.sha256")
    return rows


def main():
    rows = extend3(Q.extend(P.load()))
    lines = ["% Sinh tự động bởi code/p3d_numbers.py (p3c_numbers + P3/explore_r3). KHÔNG SỬA TAY.", "\\makeatletter",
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
