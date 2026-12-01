"""N01 P1 Việc 3 — E2: tách phương sai, logistic coverage ~ CV/ρ/n, cấy savings. KHÁM PHÁ. DESIGN §2.
Đầu ra: P1/e2_variance.csv, P1/e2_logit.csv, P1/e2_implant.csv"""
import numpy as np, pandas as pd, statsmodels.api as sm
import p1_common as U, p1_m1 as M

FS = [0.02, 0.05, 0.10, 0.20]


def var_rows(g, label, value, tag):
    s = g.savings / g.E_actual; se = g.h / g.q / g.E_actual
    vt, vm = s.var(ddof=1), float((se ** 2).mean())
    mad = float(np.median(np.abs(s - s.median())) * 1.4826)
    return dict(**tag, group_by=label, group=value, n=len(g), var_total=vt, var_model=vm, frac_unexplained=1 - vm / vt if vt > 0 else np.nan,
                var_total_robust=mad ** 2, frac_unexplained_robust=1 - vm / mad ** 2 if mad > 0 else np.nan,
                median_abs_s_pct=float(np.median(np.abs(s)) * 100), median_se_pct=float(np.median(se) * 100), coverage=g.contains0.mean())


def main():
    vrows, lrows, irows = [], [], []
    for ver, rule in M.COMBOS_SINGLE:
        x = M.load(ver, rule)
        vc = x.drop_duplicates("building_id").usage.value_counts()
        x["use3"] = x.usage.where(x.usage.isin(vc[vc >= 20].index), "Other")   # loại toà < 20 toà → Other
        for (dr, per, m), g in x.groupby(["direction", "period_m", "method"]):
            tag = dict(version=ver, rule=rule, direction=dr, period_m=per, method=m)
            if per == 12:
                g = g.copy()
                g["cv_t"] = pd.qcut(g.cv_rmse_pct, 3, labels=["T1", "T2", "T3"]).astype(str)
                g["rho_t"] = pd.qcut(g.rho_hat, 3, labels=["T1", "T2", "T3"]).astype(str)
                vrows.append(var_rows(g, "all", "all", tag))
                for col, lab in (("site_id", "site"), ("use3", "usage"), ("cv_t", "cv_tercile"), ("rho_t", "rho_tercile")):
                    for v, gg in g.groupby(col):
                        if len(gg) >= 5: vrows.append(var_rows(gg, lab, v, tag))
                # logistic
                z = lambda v: (v - v.mean()) / v.std(ddof=0)
                for spec, cols in (("cv_rho_logn", ["cv_rmse_pct", "rho_hat", "n_base"]), ("cv_only", ["cv_rmse_pct"])):
                    X = pd.DataFrame({c: z(np.log(g[c]) if c == "n_base" else g[c]) for c in cols}).fillna(0)
                    try:
                        res = sm.Logit(g.contains0.astype(float).values, sm.add_constant(X)).fit(disp=0)
                        ci = res.conf_int()
                        for c in res.params.index:
                            lrows.append(dict(**tag, spec=spec, term=c, coef=res.params[c], ci_lo=ci.loc[c, 0], ci_hi=ci.loc[c, 1], p=res.pvalues[c], n=len(g)))
                    except Exception as e:
                        lrows.append(dict(**tag, spec=spec, term="ERROR", coef=np.nan, note=repr(e)[:100]))
            # cấy savings (chiều xuôi) — khoảng gốc và LOSO S1 global
            if dr == "forward":
                cal = M.loso_single(g, "S1", "global")
                for f in FS:
                    shift = f * g.E_actual
                    cov_raw = ((g.lower + shift - shift <= 0) & (g.upper + shift - shift >= 0)).mean()   # = placebo theo cấu trúc
                    claim_raw = (g.lower + shift > 0).mean()
                    shc = f * cal.E_actual
                    cov_cal = ((cal.lo_cal <= 0) & (cal.hi_cal >= 0)).mean()
                    claim_cal = (cal.lo_cal + shc > 0).mean()
                    irows.append(dict(**tag, implant_frac=f, n=len(g), contain_implant_raw=cov_raw, claim_rate_raw=claim_raw,
                                      contain_implant_loso=cov_cal, claim_rate_loso=claim_cal, claim_rate_placebo_raw=g.claim.mean(),
                                      claim_rate_placebo_loso=float((cal.lo_cal > 0).mean())))
    U.write_csv(pd.DataFrame(vrows), U.P1 / "e2_variance.csv", float_format="%.5f")
    U.write_csv(pd.DataFrame(lrows), U.P1 / "e2_logit.csv", float_format="%.4f")
    U.write_csv(pd.DataFrame(irows), U.P1 / "e2_implant.csv", float_format="%.4f")
    v = pd.DataFrame(vrows); print(v[(v.group_by == "all")][["version", "rule", "direction", "method", "n", "frac_unexplained", "frac_unexplained_robust", "median_abs_s_pct", "median_se_pct"]].round(3).to_string())
    l = pd.DataFrame(lrows); print(l[(l.version == "cleaned") & (l.term != "const")][["direction", "method", "spec", "term", "coef", "ci_lo", "ci_hi"]].round(3).to_string())
    i = pd.DataFrame(irows); print(i[(i.version == "cleaned") & (i.period_m == 12)][["method", "implant_frac", "claim_rate_raw", "claim_rate_loso", "contain_implant_loso"]].round(3).to_string())


if __name__ == "__main__":
    main()
