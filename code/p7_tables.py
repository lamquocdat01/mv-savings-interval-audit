"""N01 P7 — bảng LaTeX v6 = bảng v5 (p3d_tables) + tab_repl (lặp lại GoiEner, EWELD). Mọi số qua \\nm{}."""
import p3c_tables as Q
import p3d_tables as D
import p3_tables as T

PAPER = T.PAPER; n = T.n


def tab_repl():
    a = lambda p, d, k: n(f"repl.{p}.{d}.12.ASH.{k}")
    rows = [
        ("R-H1 (C)", "All six Wilson upper bounds below 70\\%",
         f"Met: coverage {n('repl.NR.all.cov-min')}--{n('repl.NR.all.cov-max')}\\%; largest upper bound {n('repl.NR.all.max.wilson-hi')}\\%",
         f"Met: coverage {n('repl.HH.all.cov-min')}--{n('repl.HH.all.cov-max')}\\%; largest upper bound {n('repl.HH.all.max.wilson-hi')}\\%"),
        ("R-H3 (C)", "ASHRAE-14 inflated coverage in 90--98\\%, both directions",
         f"\\textbf{{Not met}}: {a('NR','forward','coverage-cal')}\\% (Wilson {a('NR','forward','cal-wilson-lo')}--{a('NR','forward','cal-wilson-hi')}; provinces {a('NR','forward','cov-provboot-lo')}--{a('NR','forward','cov-provboot-hi')}) / "
         f"{a('NR','reverse','coverage-cal')}\\% ({a('NR','reverse','cal-wilson-lo')}--{a('NR','reverse','cal-wilson-hi')}; {a('NR','reverse','cov-provboot-lo')}--{a('NR','reverse','cov-provboot-hi')})$^{{a}}$",
         f"Met: {a('HH','forward','coverage-cal')}\\% ({a('HH','forward','cal-wilson-lo')}--{a('HH','forward','cal-wilson-hi')}) / {a('HH','reverse','coverage-cal')}\\% ({a('HH','reverse','cal-wilson-lo')}--{a('HH','reverse','cal-wilson-hi')})"),
        ("R-H3b (C)", "Median minimum claimable savings at least 15\\% (ASHRAE-14)",
         f"Met: {a('NR','forward','minclaim-median-pct')}\\% [{a('NR','forward','minclaim-boot-lo')}--{a('NR','forward','minclaim-boot-hi')}] / {a('NR','reverse','minclaim-median-pct')}\\% [{a('NR','reverse','minclaim-boot-lo')}--{a('NR','reverse','minclaim-boot-hi')}]",
         f"Met: {a('HH','forward','minclaim-median-pct')}\\% [{a('HH','forward','minclaim-boot-lo')}--{a('HH','forward','minclaim-boot-hi')}] / {a('HH','reverse','minclaim-median-pct')}\\% [{a('HH','reverse','minclaim-boot-lo')}--{a('HH','reverse','minclaim-boot-hi')}]"),
        ("R-X (P)", "BDG2 factors applied unchanged (ASHRAE-14)",
         f"{n('repl.RX.NR.forward.ASH.coverage-cal')} / {n('repl.RX.NR.reverse.ASH.coverage-cal')}\\%", f"{n('repl.RX.HH.forward.ASH.coverage-cal')} / {n('repl.RX.HH.reverse.ASH.coverage-cal')}\\%"),
        ("R-T (P)", "Factor from the 2017--2018 exploration pair applied to 2018--2019, forward",
         "No exploration points in 2017--2018", f"ASHRAE-14 {n('repl.RT.HH.2018-2019.ASH.coverage-cal')}\\% (factor from {n('repl.RT.learn.n')} points); Bayesian factor infinite"),
        ("R-M (P)", "One, two or three baseline years predicting 2019",
         f"Not run: {n('repl.cnt.multi.giu-kin.NR.count')} held-out points with 2016--2019", f"Not run: {n('repl.cnt.multi.giu-kin.HH.count')} held-out points"),
        ("R-C (P)", "Known change 2019$\\to$2020: nominal ASHRAE-14 intervals excluding zero, vs.\\ placebo 2018$\\to$2019",
         f"{n('repl.RC.NR.2019-2020.ASH.excl0.cov')}\\% ($n={n('repl.RC.NR.2019-2020.ASH.n')}$) vs.\\ {n('repl.RC.NR.placebo.ASH.excl0.cov')}\\%",
         f"{n('repl.RC.HH.2019-2020.ASH.excl0.cov')}\\% ($n={n('repl.RC.HH.2019-2020.ASH.n')}$) vs.\\ {n('repl.RC.HH.placebo.ASH.excl0.cov')}\\%"),
    ]
    body = "\n".join(f"{r[0]} & {r[1]} & {r[2]} & {r[3]} \\\\" for r in rows)
    ew = (f"EWELD (D1) & Same test, one Chinese city, industrial and commercial customers ($n={n('repl.ew.n')}$) & \\multicolumn{{2}}{{>{{\\raggedright\\arraybackslash}}X}}{{Nominal ASHRAE-14 "
          f"{n('repl.ew.forward.ASH.coverage')} / {n('repl.ew.reverse.ASH.coverage')}\\%; with BDG2 factors {n('repl.ew.forward.ASH.coverage-cal')} / {n('repl.ew.reverse.ASH.coverage-cal')}\\%}} \\\\")
    return f"""\\begin{{table*}}[!tp]\\centering\\footnotesize
\\caption{{Pre-specified replication on GoiEner held-out provinces, 2018$\\to$2019 and 2019$\\to$2018, 12 months (forward / reverse). Thresholds are those of the original plan. NR: non-residential supply points ($n={a('NR','forward','n')}$, {n('repl.cnt.giu-kin.NR.provinces-final.count')} provinces). HH: households ($n={a('HH','forward','n')}$; Bayesian AR(1) on a hash-selected subsample of {n('repl.HH.forward.12.BAY.n')}). Labels: C, confirmatory; P, pre-specified descriptive; D1, descriptive, single city. Brackets: bootstrap over points. $^{{a}}$Province bootstrap with only {n('repl.cnt.giu-kin.NR.provinces-final.count')} clusters.}}\\label{{tab:repl}}
\\begin{{tabularx}}{{\\linewidth}}{{@{{}}>{{\\raggedright\\arraybackslash}}p{{0.09\\linewidth}}>{{\\raggedright\\arraybackslash}}p{{0.22\\linewidth}}>{{\\raggedright\\arraybackslash}}X>{{\\raggedright\\arraybackslash}}X@{{}}}}\\toprule
Test & Rule or definition & GoiEner NR & GoiEner HH \\\\\\midrule
{body}
\\midrule
{ew}
\\bottomrule\\end{{tabularx}}\\end{{table*}}
"""


def tab_compare():
    s = D.fix(Q.tab_compare())
    old = "Rule-based cleaning; screens as sensitivity \\\\"
    assert old in s
    return s.replace("Analysis plan hashed before held-out data were opened (self-recorded, not registered)",
                     "Analysis plans hashed before held-out data were opened; the replication plan was pushed to a public repository before its held-out fits")


if __name__ == "__main__":
    for name, f in (("tab_data", Q.tab_data), ("tab_hyp", Q.tab_hyp), ("tab_sens", Q.tab_sens), ("tab_sites", Q.tab_sites), ("tab_r2", Q.tab_r2)):
        (PAPER / f"{name}.tex").write_text(D.fix(f()), encoding="utf-8")
    (PAPER / "tab_models.tex").write_text(D.tab_models(), encoding="utf-8")
    (PAPER / "tab_compare.tex").write_text(tab_compare(), encoding="utf-8")
    (PAPER / "tab_repl.tex").write_text(tab_repl(), encoding="utf-8")
    print("ok")
