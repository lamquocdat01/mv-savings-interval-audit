"""N01 P3d — bảng LaTeX v5: p3c_tables + đổi "preregistered" → "pre-specified" + bảng độ nhạy mô hình (tab_models, exploratory second round)."""
import p3c_tables as Q
import p3_tables as T

PAPER = T.PAPER; n = T.n
SUB = [("Preregistered hypotheses", "Pre-specified hypotheses"), ("Preregistered rule", "Pre-specified rule"),
       ("Preregistered sensitivity analyses", "Pre-specified sensitivity analyses"), ("Not preregistered;", "Not pre-specified;"),
       ("as preregistered", "as pre-specified"),
       ("Preregistered before held-out data were opened (self-hashed)", "Analysis plan hashed before held-out data were opened (self-recorded, not registered)")]


def fix(s):
    for a, b in SUB: s = s.replace(a, b)
    assert "reregist" not in s, s[:200]
    return s


ROWS = [("M0", "Daily signature (main)", [("ASH", "ASHRAE-14"), ("NW", "Newey--West"), ("BAY", "Bayesian AR(1)")]),
        ("MCAL", "Daily, + holidays, months", [("ASH", "ASHRAE-14"), ("NW", "Newey--West"), ("BAY", "Bayesian AR(1)")]),
        ("TOWTh", "TOWT, hourly residuals", [("ASH", "ASHRAE-14"), ("NW", "Newey--West")]),
        ("TOWTd", "TOWT, daily residuals", [("ASH", "ASHRAE-14"), ("NW", "Newey--West")])]


def tab_models():
    body = []
    for tag, label, meths in ROWS:
        for i, (m, ml) in enumerate(meths):
            b = f"md.{tag}.{m}"
            cv = n(f"{b}.forward.cv-daily-median-pct") if i == 0 else ""
            body.append(f"{label if i == 0 else ''} & {cv} & {ml} & {n(b + '.forward.coverage')} / {n(b + '.reverse.coverage')} & "
                        f"{n(b + '.forward.qhat')} / {n(b + '.reverse.qhat')} & {n(b + '.forward.coverage-cal')} / {n(b + '.reverse.coverage-cal')} & "
                        f"{n(b + '.forward.minclaim-median-pct')} / {n(b + '.reverse.minclaim-median-pct')} \\\\")
        body.append("\\addlinespace")
    body = "\n".join(body[:-1])
    return f"""\\begin{{table*}}[!tp]\\centering\\footnotesize
\\caption{{Baseline-model sensitivity on the nine exploration sites ({n('md.M0.ASH.forward.n')} buildings), 12 months, forward / reverse (exploratory, post-review second round; specification hashed before the models were fitted). Coverage: nominal 95\\% intervals. $\\hat q$: factor for 95\\% coverage over all exploration buildings. LOSO: coverage with the factor learned on the other eight sites. Threshold: median minimum claimable savings with the LOSO factor. CV(RMSE) is daily, forward. TOWT: time-of-week-and-temperature model fitted on hourly data; Bayesian AR(1) was not run for it. No held-out series was used.}}\\label{{tab:models}}
\\begin{{tabularx}}{{\\linewidth}}{{@{{}}>{{\\raggedright\\arraybackslash}}Xrlcccc@{{}}}}\\toprule
Baseline model & CV (\\%) & Interval & Coverage (\\%) & $\\hat q$ & LOSO (\\%) & Threshold (\\%) \\\\\\midrule
{body}
\\bottomrule\\end{{tabularx}}\\end{{table*}}
"""


if __name__ == "__main__":
    for name, f in (("tab_data", Q.tab_data), ("tab_hyp", Q.tab_hyp), ("tab_sens", Q.tab_sens), ("tab_sites", Q.tab_sites), ("tab_compare", Q.tab_compare),
                    ("tab_r2", Q.tab_r2), ("tab_models", tab_models)):
        (PAPER / f"{name}.tex").write_text(fix(f()), encoding="utf-8")
    print("ok")
