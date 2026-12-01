"""N01 P3 Việc 2 — sinh bảng LaTeX (mọi số qua \\nm{khoá}) vào P3/paper/tab_*.tex."""
import pandas as pd
import p1_common as U

PAPER = U.ROOT / "P3" / "paper"
M = [("ASH", "ASHRAE-14"), ("NW", "Newey--West"), ("BAY", "Bayesian AR(1)")]
n = lambda k: f"\\nm{{{k}}}"


def tab_data():
    rows = []
    for site in ("Bull", "Gator", "Lamb"):
        rows.append(f"Held-out BDG2: {site} & {n(f'filter.main.{site}.candidates')} & {n(f'filter.main.{site}.kept')} & {n(f'filter.L1.{site}.kept')} & {n(f'filter.L2p.{site}.kept')} \\\\")
    rows.append(f"Held-out BDG2: total & {n('filter.main.ALL.candidates')} & {n('filter.main.ALL.kept')} & {n('filter.L1.ALL.kept')} & {n('filter.L2p.ALL.kept')} \\\\")
    rows.append("\\midrule")
    rows.append(f"Exploration BDG2: {n('bdg2.sites.explore.n')} sites & {n('explore.filter.candidates')} & {n('explore.filter.kept')} & -- & -- \\\\")
    rows.append(f"UCI held-out half (active all four years) & {n('uci.split.giukin.n')} & {n('uci-hold.all12.ASH.n')} & -- & -- \\\\")
    rows.append(f"UCI exploration half (active all four years) & {n('uci.split.khampha.n')} & {n('uci-explore.all12.ASH.n')} & -- & -- \\\\")
    body = "\n".join(rows)
    return f"""\\begin{{table}}[!htbp]\\centering\\small
\\caption{{Buildings and customers retained by each cleaning rule. Candidates are BDG2 electricity meters with at most 5\\% missing hours. Rule L2 (primary) masks constant runs longer than 24\\,h and zero or negative readings, and keeps a meter if each year has at least 90\\% complete days and every month at least 20. L1 removes meters with a constant run longer than one week. L2$'$ relaxes L2 to 85\\% of days and allows one month below 20 days.}}\\label{{tab:data}}
\\begin{{tabular}}{{lrrrr}}\\toprule
Set & Candidates & L2 (primary) & L1 & L2$'$ \\\\\\midrule
{body}
\\bottomrule\\end{{tabular}}\\end{{table}}
"""


def tab_hyp():
    r = []
    r.append(f"H1 & 12-month coverage of all three methods has Wilson upper bound $<70\\%$, both directions & Upper bounds: ASHRAE-14 {n('H.H1.ASH.forward.value')}/{n('H.H1.ASH.reverse.value')}, Newey--West {n('H.H1.NW.forward.value')}/{n('H.H1.NW.reverse.value')}, Bayesian AR(1) {n('H.H1.BAY.forward.value')}/{n('H.H1.BAY.reverse.value')}\\% & Supported \\\\")
    r.append(f"H2 & Standardised CV(RMSE) coefficient in a logistic model of coverage $>0$ with 95\\% CI excluding 0 (ASHRAE-14, forward) & {n('H.H2.ASH.forward.value')} [{n('H.H2.ASH.forward.ci-lo')}, {n('H.H2.ASH.forward.ci-hi')}]; reverse (secondary) {n('H.H2.ASH.reverse.value')} [{n('H.H2.ASH.reverse.ci-lo')}, {n('H.H2.ASH.reverse.ci-hi')}] & Not supported \\\\")
    r.append(f"H3 & With $\\hat q$ fixed from exploration sites, pooled held-out coverage in [90\\%, 98\\%] (ASHRAE-14, both directions) & {n('H.H3.ASH.forward.value')}\\% [{n('H.H3.ASH.forward.ci-lo')}, {n('H.H3.ASH.forward.ci-hi')}] / {n('H.H3.ASH.reverse.value')}\\% [{n('H.H3.ASH.reverse.ci-lo')}, {n('H.H3.ASH.reverse.ci-hi')}] & Supported \\\\")
    r.append(f"H3b & Median minimum claimable savings $\\geq 15\\%$ (ASHRAE-14, 12 months, both directions) & {n('H.H3b.ASH.forward.value')}\\% [{n('H.H3b.ASH.forward.ci-lo')}, {n('H.H3b.ASH.forward.ci-hi')}] / {n('H.H3b.ASH.reverse.value')}\\% [{n('H.H3b.ASH.reverse.ci-lo')}, {n('H.H3b.ASH.reverse.ci-hi')}] & Supported \\\\")
    r.append(f"H4 & Descriptive: range of $\\hat q$ across 12 ordered year pairs (UCI held-out half) & {n('uci-hold.all12.ASH.qhat-min')}--{n('uci-hold.all12.ASH.qhat-max')} (excluding 2011: {n('uci-hold.no2011.ASH.qhat-min')}--{n('uci-hold.no2011.ASH.qhat-max')}) & Descriptive \\\\")
    body = "\n".join(r)
    return f"""\\begin{{table*}}[!tp]\\centering\\small
\\caption{{Preregistered hypotheses, decision rules and confirmatory results on held-out buildings ($n={n('hold.forward.12.ASH.n')}$; forward/reverse). Brackets give 95\\% Wilson intervals (H3), bootstrap intervals over buildings (H3b) or Wald intervals (H2).}}\\label{{tab:hyp}}
\\begin{{tabular}}{{p{{0.05\\linewidth}}p{{0.36\\linewidth}}p{{0.40\\linewidth}}p{{0.11\\linewidth}}}}\\toprule
& Preregistered rule & Result & Decision \\\\\\midrule
{body}
\\bottomrule\\end{{tabular}}\\end{{table*}}
"""


def tab_sens():
    sets = [("cleanedL2", "Cleaned files, rule L2"), ("L1", "Rule L1 (drop constant runs $>1$ week)"), ("L2p", "Rule L2$'$ (relaxed)"),
            ("K50", "Screen: drop $|\\hat S|/\\hat E>50\\%$"), ("K30", "Screen: drop $|\\hat S|/\\hat E>30\\%$"), ("gap1", "1\\% of hours masked in 6-h blocks")]
    r = [f"Primary (raw, L2) & {n('hold.forward.12.ASH.n')} & {n('hold.forward.12.ASH.coverage')} / {n('hold.reverse.12.ASH.coverage')} & {n('hold.forward.12.ASH.coverage-cal')} / {n('hold.reverse.12.ASH.coverage-cal')} & {n('hold.forward.12.ASH.minclaim-median-pct')} / {n('hold.reverse.12.ASH.minclaim-median-pct')} \\\\"]
    for k, lab in sets:
        r.append(f"{lab} & {n(f'sens.{k}.forward.ASH.n')} & {n(f'sens.{k}.forward.ASH.coverage')} / {n(f'sens.{k}.reverse.ASH.coverage')} & {n(f'sens.{k}.forward.ASH.coverage-cal')} / {n(f'sens.{k}.reverse.ASH.coverage-cal')} & {n(f'sens.{k}.forward.ASH.minclaim-median-pct')} / {n(f'sens.{k}.reverse.ASH.minclaim-median-pct')} \\\\")
    r.append("5\\% or 10\\% of hours masked & 0 & \\multicolumn{3}{l}{no building passes rule L2} \\\\")
    body = "\n".join(r)
    return f"""\\begin{{table}}[!htbp]\\centering\\small
\\caption{{Preregistered sensitivity analyses on held-out buildings, ASHRAE-14, 12 months (forward / reverse, \\%). $n$ is the forward count. Inflated intervals use the fixed factor learned on exploration sites (for the screens, the factor of the matching screen).}}\\label{{tab:sens}}
\\begin{{tabular}}{{p{{0.34\\linewidth}}rccc}}\\toprule
Analysis & $n$ & Nominal coverage & Inflated coverage & Min.\\ claimable \\\\\\midrule
{body}
\\bottomrule\\end{{tabular}}\\end{{table}}
"""


def tab_sites():
    t = pd.read_csv(U.ROOT / "P3" / "table_sites_posthoc.csv")
    order = [("exploration", s) for s in sorted(t[t.set == "exploration"].site_id.unique())] + [("held-out", "Bull"), ("held-out", "Gator")]
    r = []
    for st, s in order:
        cells = " & ".join(n(f"posthoc.{s}.{d}.{m}.coverage") for d in ("forward", "reverse") for m, _ in M)
        r.append(f"{s} ({st}) & {n(f'posthoc.{s}.forward.ASH.n')} & {cells} \\\\")
    body = "\n".join(r)
    return f"""\\begin{{table}}[!htbp]\\centering\\small
\\caption{{Descriptive, post hoc: 12-month placebo coverage (\\%) of nominal 95\\% intervals by site (raw files, rule L2). Not preregistered; computed from the stored intervals without refitting.}}\\label{{tab:sites}}
\\begin{{tabular}}{{lrcccccc}}\\toprule
& & \\multicolumn{{3}}{{c}}{{Forward}} & \\multicolumn{{3}}{{c}}{{Reverse}} \\\\\\cmidrule(lr){{3-5}}\\cmidrule(lr){{6-8}}
Site & $n$ & ASH & NW & Bayes & ASH & NW & Bayes \\\\\\midrule
{body}
\\bottomrule\\end{{tabular}}\\end{{table}}
"""


def tab_compare():
    return f"""\\begin{{table*}}[!tp]\\centering\\small
\\caption{{How this study differs from the two closest evaluations of savings-uncertainty methods.}}\\label{{tab:compare}}
\\begin{{tabular}}{{p{{0.17\\linewidth}}p{{0.24\\linewidth}}p{{0.24\\linewidth}}p{{0.27\\linewidth}}}}\\toprule
& Touzani et al. \\cite{{touzani2019evaluation}} & Gondian et al. \\cite{{gondian2026validation}} & This study \\\\\\midrule
Data & {n('lit.touzani.n')} real commercial buildings, two regions & {n('lit.gondian.n')} simulated dwellings & {n('explore.filter.kept')} exploration and {n('filter.main.ALL.kept')} held-out real buildings; {n('uci-explore.all12.ASH.n')} + {n('uci-hold.all12.ASH.n')} UCI customers \\\\
Screening & Visual removal of anomalous changes & Vacation days filtered & Rule-based cleaning only; screens reported as sensitivity \\\\
Time direction & One (latest 12 months) & All ordered year pairs (simulated) & Both directions; 12 ordered pairs in UCI \\\\
Interval methods & ASHRAE Guideline 14, k-fold CV & OLS, Ruch, Newey--West, ASHRAE, CV, Bayesian AR(1) & ASHRAE-14, Newey--West, Bayesian AR(1); OLS reference \\\\
Best reported coverage & $\\approx${n('lit.touzani.uicf.frac')}\\% (daily linear model) & $\\approx${n('lit.gondian.icp.frac')}\\% (Bayesian AR(1), Newey--West) & {n('hold.forward.12.ASH.coverage')}\\% (held-out, ASHRAE-14, forward) \\\\
Explanation offered & Residual autocorrelation & Autocorrelation level $\\rho$ & Building-level between-year level changes \\\\
Correction / claim threshold & None & Bayesian AR(1) & Fixed cross-building inflation; minimum claimable savings \\\\
Protocol & -- & -- & Preregistered, hashed before held-out data were opened \\\\
\\bottomrule\\end{{tabular}}\\end{{table*}}
"""


if __name__ == "__main__":
    for name, f in (("tab_data", tab_data), ("tab_hyp", tab_hyp), ("tab_sens", tab_sens), ("tab_sites", tab_sites), ("tab_compare", tab_compare)):
        (PAPER / f"{name}.tex").write_text(f(), encoding="utf-8")
    print("ok")
