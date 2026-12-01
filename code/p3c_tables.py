"""N01 P3c — bảng LaTeX v3 (mọi số qua \\nm{}). Bảng không tràn lề (tabularx), thêm cột Zou 2026 (M11), chú thích H3 (S2), dòng cleaned (M10),
bảng phân tích khám phá sau phản biện (tab_r2). Ghi P3/paper/tab_*.tex."""
import p3_tables as T

PAPER = T.PAPER; n = T.n


def tab_data():
    s = T.tab_data().replace("\\begin{tabular}{lrrrr}", "\\begin{tabularx}{\\linewidth}{Xrrrr}").replace("\\end{tabular}", "\\end{tabularx}")
    return s.replace("Candidates are BDG2 electricity meters with at most 5\\% missing hours.",
                     f"Candidates are BDG2 electricity meters with at most 5\\% missing hours. Retention under L2 was {n('retain.explore.frac')}\\% (exploration) and {n('retain.hold.frac')}\\% (held-out).")


def tab_hyp():
    s = T.tab_hyp().replace("\\begin{tabular}{p{0.05\\linewidth}p{0.36\\linewidth}p{0.40\\linewidth}p{0.11\\linewidth}}",
                            "\\begin{tabularx}{\\linewidth}{@{}lXXl@{}}").replace("\\end{tabular}", "\\end{tabularx}")
    s = s.replace("& Not supported \\\\", "& Inconclusive \\\\")
    s = s.replace("& Supported \\\\\nH3b", f"& Supported$^{{a}}$ \\\\\nH3b")
    s = s.replace("Brackets give 95\\% Wilson intervals (H3), bootstrap intervals over buildings (H3b) or Wald intervals (H2).",
                  "Brackets give 95\\% Wilson intervals (H3), bootstrap intervals over buildings (H3b) or Wald intervals (H2); these intervals treat buildings as independent. "
                  f"$^{{a}}$H3 was judged on the point estimates, as preregistered ({n('hold.forward.12.ASH.coverage-cal.k.count')}/{n('hold.forward.12.ASH.n')} and "
                  f"{n('hold.reverse.12.ASH.coverage-cal.k.count')}/{n('hold.reverse.12.ASH.n')} buildings). Both Wilson intervals extend beyond the 90--98\\% range, and the "
                  f"effective sample size is close to one site (Bull, {n('filter.main.Bull.kept')} buildings) in the same year pair as the exploration data.")
    return s


def tab_sens():
    s = T.tab_sens().replace("\\begin{tabular}{p{0.34\\linewidth}rccc}", "\\begin{tabularx}{\\linewidth}{Xrccc}").replace("\\end{tabular}", "\\end{tabularx}")
    return s.replace("(for the screens, the factor of the matching screen).}",
                     "(for the screens, the factor of the matching screen). The cleaned files give the same values as the raw files because, after rule L2, the two versions are identical "
                     f"(checked on the exploration sites: {n('r2.rawcl.hours-before.count')} differing hours in {n('r2.rawcl.buildings-before.count')} buildings before L2, "
                     f"{n('r2.rawcl.hours-after.count')} after; exploratory). The screens removed {n('sens.K50.forward.ASH.n-dropped')}/{n('sens.K50.reverse.ASH.n-dropped')} (50\\%) "
                     f"and {n('sens.K30.forward.ASH.n-dropped')}/{n('sens.K30.reverse.ASH.n-dropped')} (30\\%) buildings.}}")


def tab_sites():
    s = T.tab_sites().replace("\\begin{tabular}{lrcccccc}", "\\begin{tabular*}{\\linewidth}{@{\\extracolsep{\\fill}}lrcccccc}").replace("\\end{tabular}", "\\end{tabular*}")
    return s.replace("Not preregistered; computed from the stored intervals without refitting.}",
                     "Not preregistered; computed from the stored intervals without refitting. Exploration rows are exploratory; Bull and Gator rows are held-out descriptive.}")


def tab_compare():
    return f"""\\begin{{table*}}[!tp]\\centering\\footnotesize
\\caption{{How this study differs from the closest evaluations of savings estimation and its uncertainty. Entries for Zou et al.\\ are taken from the abstract only.}}\\label{{tab:compare}}
\\begin{{tabularx}}{{\\linewidth}}{{@{{}}>{{\\raggedright\\arraybackslash}}p{{0.13\\linewidth}}>{{\\raggedright\\arraybackslash}}X>{{\\raggedright\\arraybackslash}}X>{{\\raggedright\\arraybackslash}}X>{{\\raggedright\\arraybackslash}}X@{{}}}}\\toprule
& Touzani et al.\\ \\cite{{touzani2019evaluation}} & Gondian et al.\\ \\cite{{gondian2026validation}} & Zou et al.\\ \\cite{{zou2026demonstrating}} & This study \\\\\\midrule
Target & Coverage of savings intervals & Coverage of savings intervals & Accuracy of savings point estimates & Coverage of savings intervals; claim threshold \\\\
Data & {n('lit.touzani.n')} real commercial buildings, two regions & {n('lit.gondian.n')} simulated dwellings & {n('lit.zou.n')} buildings, hourly, two years, public dataset; virtual intervention & {n('explore.filter.kept')} exploration and {n('filter.main.ALL.kept')} held-out real buildings; {n('uci-explore.all12.ASH.n')} + {n('uci-hold.all12.ASH.n')} UCI customers \\\\
M\\&V design & Pre--post & Pre--post & Randomised switching vs.\\ pre--post & Pre--post placebo \\\\
Screening & Visual removal of anomalous changes & Vacation days filtered & -- & Rule-based cleaning; screens as sensitivity \\\\
Time direction & One (latest 12 months) & All ordered year pairs (simulated) & -- & Both directions; 12 ordered pairs in UCI \\\\
Interval methods & ASHRAE Guideline 14, k-fold CV & OLS, Ruch, Newey--West, ASHRAE, CV, Bayesian AR(1) & -- & ASHRAE-14, Newey--West, Bayesian AR(1); OLS reference \\\\
Best reported coverage & $\\approx${n('lit.touzani.uicf.frac')}\\% (daily linear model) & $\\approx${n('lit.gondian.icp.frac')}\\% (Bayesian AR(1), Newey--West) & -- & {n('hold.forward.12.ASH.coverage')}\\% (held-out, ASHRAE-14, forward) \\\\
Explanation & Residual autocorrelation & Autocorrelation level $\\rho$ & Non-routine events confound pre--post M\\&V & Not identified (Section~\\ref{{sec:rq2}}) \\\\
Correction / claim threshold & None & Bayesian AR(1) & Randomised M\\&V for switchable measures & Fixed cross-building inflation; minimum claimable savings \\\\
Protocol & -- & -- & -- & Preregistered before held-out data were opened (self-hashed) \\\\
\\bottomrule\\end{{tabularx}}\\end{{table*}}
"""


def tab_r2():
    r = [
        ("Leave-one-site-out factor", "Factor learned on 8 sites, applied to the 9th; 12 months, three methods",
         f"Pooled inflated coverage {n('r2.loso.all.cov-min')}--{n('r2.loso.all.cov-max')}\\%; per site {n('r2.loso.all.cov-sitemin')}--{n('r2.loso.ASH.forward.cov-sitemax')}\\%; median threshold (ASHRAE-14) {n('r2.loso.ASH.minclaim-min-pct')}--{n('r2.loso.ASH.minclaim-max-pct')}\\%"),
        ("Site-cluster bootstrap of $\\hat q$", "Resample the 9 sites; ASHRAE-14",
         f"{n('r2.qclu.ASH.forward.qhat')} ({n('r2.qclu.ASH.forward.qhat-lo')}--{n('r2.qclu.ASH.forward.qhat-hi')}) forward; {n('r2.qclu.ASH.reverse.qhat')} ({n('r2.qclu.ASH.reverse.qhat-lo')}--{n('r2.qclu.ASH.reverse.qhat-hi')}) reverse; single-site factors {n('r2.qclu.ASH.both.qhat-sitemin')}--{n('r2.qclu.ASH.both.qhat-sitemax')}"),
        ("Newey--West lag", f"Lags 4, 10, 30, 90, 180 days; {n('r2.nw.n')} buildings",
         f"Forward {n('r2.nw.forward.L4.coverage')}, {n('r2.nw.forward.L10.coverage')}, {n('r2.nw.forward.L30.coverage')}, {n('r2.nw.forward.L90.coverage')}, {n('r2.nw.forward.L180.coverage')}\\%; reverse {n('r2.nw.reverse.L4.coverage')}, {n('r2.nw.reverse.L10.coverage')}, {n('r2.nw.reverse.L30.coverage')}, {n('r2.nw.reverse.L90.coverage')}, {n('r2.nw.reverse.L180.coverage')}\\%"),
        ("Placebo within one year", "Baseline January--September, prediction October--December of the same year",
         f"Coverage {n('r2.wy.within.range.cov-min')}--{n('r2.wy.within.range.cov-max')}\\%, vs.\\ {n('r2.wy.between-OND.range.cov-min')}--{n('r2.wy.between-OND.range.cov-max')}\\% for October--December of the other year"),
        ("Variance decomposition", "Site share (ICC) of standardised placebo savings; growth of median $|z|$ from 3 to 12 months",
         f"ICC $\\le${n('r2.icc.z.max')}; growth factor {n('r2.zg.growth-min')}--{n('r2.zg.growth-max')} (constant under modelled noise, about 2 under a persistent level shift)"),
        ("Mild screens", "Drop $|\\hat S|/\\hat E>$ 5, 10, 15, 20\\%; ASHRAE-14",
         f"Removed {n('r2.scr.T5.forward.n-dropped')}, {n('r2.scr.T10.forward.n-dropped')}, {n('r2.scr.T15.forward.n-dropped')}, {n('r2.scr.T20.forward.n-dropped')} buildings (forward); coverage {n('r2.scr.T5.forward.coverage')}, {n('r2.scr.T10.forward.coverage')}, {n('r2.scr.T15.forward.coverage')}, {n('r2.scr.T20.forward.coverage')}\\%"),
        ("Fit strata", "CV(RMSE) quartiles; Guideline 14 monthly criterion",
         f"Coverage {n('r2.fit.forward.cvqQ1.coverage')}\\% (best-fit quartile) to {n('r2.fit.forward.cvqQ4.coverage')}\\% (worst), forward; criterion met {n('r2.fit.forward.g14m-pass.coverage')}\\% vs.\\ not met {n('r2.fit.forward.g14m-fail.coverage')}\\%"),
        ("UCI year pairs", "Factor per ordered pair; adjacent vs.\\ non-adjacent",
         f"Adjacent {n('r2.uci.explore.adj.qhat-min')}--{n('r2.uci.explore.adj.qhat-max')} (exploration), {n('r2.uci.hold.adj.qhat-min')}--{n('r2.uci.hold.adj.qhat-max')} (held-out, stored); Spearman between halves {n('r2.uci.spearman.rho')}"),
    ]
    body = "\n".join(f"{a} & {b} & {c} \\\\" for a, b, c in r)
    return f"""\\begin{{table*}}[!tp]\\centering\\footnotesize
\\caption{{Exploratory analyses added after internal review, run on the nine exploration sites ({n('explore.filter.kept')} buildings) or the UCI exploration half only; 12 months, forward direction unless stated. The list of analyses was fixed before they were run. None used held-out series.}}\\label{{tab:r2}}
\\begin{{tabularx}}{{\\linewidth}}{{@{{}}>{{\\raggedright\\arraybackslash}}p{{0.2\\linewidth}}>{{\\raggedright\\arraybackslash}}X>{{\\raggedright\\arraybackslash}}X@{{}}}}\\toprule
Analysis & Definition & Result \\\\\\midrule
{body}
\\bottomrule\\end{{tabularx}}\\end{{table*}}
"""


if __name__ == "__main__":
    for name, f in (("tab_data", tab_data), ("tab_hyp", tab_hyp), ("tab_sens", tab_sens), ("tab_sites", tab_sites), ("tab_compare", tab_compare), ("tab_r2", tab_r2)):
        (PAPER / f"{name}.tex").write_text(f(), encoding="utf-8")
    print("ok")
