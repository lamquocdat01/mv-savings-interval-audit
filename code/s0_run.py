"""N01 S0 — B3 tính khoảng savings cho từng toà × phương pháp × kỳ.
Dùng: python s0_run.py main   → s0/intervals_by_building.csv (+ độ nhạy trong cột variant)
      python s0_run.py ext    → s0/intervals_ext.csv (tập thiếu ≤ 1 %, phân tích phụ / vùng xám)
"""
import sys, pathlib, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy import stats
import s0_core as C

SEED = 20261130
NSAMP = 10000
D = pathlib.Path(r"D:/NEW60/_data/N01")
S0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/s0")
META = pd.read_csv(r"D:/NEW60/_data/verify/bdg2/metadata.csv").set_index("building_id")
PERIODS = {3: "2017-03-31", 6: "2017-06-30", 12: "2017-12-31"}
L_MAIN = int(np.floor(366 ** 0.25))  # = 4


def run_building(args):
    idx, bid, Eser, Tser, set_name = args
    site = META.loc[bid, "site_id"]
    df = pd.DataFrame({"E": Eser, "T": Tser})
    base = df.loc["2016-01-01":"2016-12-31"].dropna()
    y, T, dow = base.E.values.astype(float), base["T"].values.astype(float), base.index.dayofweek.values
    n = len(y); Ebar_tr = y.mean()
    rows = []
    for variant, use_dow in (("main", True), ("S1_noDOW", False)):
        sel = C.select_model(T, dow, y, use_dow)
        s, th, tc = sel["struct"], sel["th"], sel["tc"]
        X = C.design(T, dow, s, th, tc, use_dow)
        b, r, sse = C.ols(X, y)
        p, nf = sel["p"], X.shape[1]
        sigma = np.sqrt(sse / (n - p)); rho = C.acf1(r)
        cv = sigma / Ebar_tr * 100
        nmbe = r.sum() / ((n - p) * Ebar_tr) * 100
        # Bayes trên dữ liệu chuẩn hoá (y / Ē_train); prior −log σ bất biến tỉ lệ
        try:
            fit = C.bayes_fit(T, dow, y / Ebar_tr, s, th, tc, use_dow)
            bay_err = ""
        except Exception as ex:  # ghi lại, không bỏ im lặng
            fit = None; bay_err = repr(ex)[:120]
        common = dict(building_id=bid, site_id=site, primaryspaceusage=META.loc[bid, "primaryspaceusage"], set=set_name,
                      variant=variant, struct=s, theta_h=th, theta_c=tc, n_base=n, rho_hat=rho, cv_rmse_pct=cv,
                      nmbe_pct=nmbe, p=p)
        for per, end in PERIODS.items():
            ob = df.loc["2017-01-01":end].dropna()
            To, do, Eo = ob["T"].values.astype(float), ob.index.dayofweek.values, ob.E.values.astype(float)
            m = len(Eo); Eact = Eo.sum()
            Xo = C.design(To, do, s, th, tc, use_dow)
            Ehat = float((Xo @ b).sum()); S = Ehat - Eact
            base_row = dict(common, period_m=per, m_obs=m, E_actual=Eact, E_pred=Ehat)
            def add(method, sub, lo, hi, q, Sx=S, extra=None):
                d = dict(base_row, method=method, sub=sub, **C.interval_metrics(Sx, lo, hi, Eact, q=q))
                if extra: d.update(extra)
                rows.append(d)
            # ASHRAE-14
            for mult in (("t", "z", "t_nprime") if variant == "main" else ("t",)):
                hw, q, nprime = C.ashrae_halfwidth(sigma, rho, n, m, Ehat / m, Ebar_tr, p, mult)
                add("ASH", mult, S - hw, S + hw, q, extra=dict(nprime=nprime))
            # Newey–West
            qn = stats.t.ppf(0.975, n - nf)
            for L in ((L_MAIN, 10, 30) if variant == "main" else (L_MAIN,)):
                v = C.nw_var_total(X, r, Xo, L)
                hw = qn * np.sqrt(max(v, 0))
                add("NW", f"L{L}", S - hw, S + hw, qn)
            # OLS iid (tham chiếu, không thuộc K1)
            if variant == "main":
                hw = qn * np.sqrt(C.ols_var_total(X, r, Xo))
                add("OLS_ref", "iid", S - hw, S + hw, qn)
            # Bayes AR(1)-1
            if fit is not None:
                rng = np.random.default_rng(SEED + idx + (0 if variant == "main" else 10000) + per * 1000000)
                tot = C.bayes_totals(fit, To, do, s, NSAMP, rng, use_dow) * Ebar_tr
                Sb = tot - Eact
                lo, hi = np.percentile(Sb, [2.5, 97.5])
                add("BAY", "AR1-1", lo, hi, 1.959964, Sx=float(Sb.mean()),
                    extra=dict(bay_rho=fit["rho"], bay_flag_rho=fit["flag_rho"], bay_flag_nonpd=fit["flag_nonpd"],
                               bay_th=fit["kappa"][(7 if use_dow else 1) + C.n_theta(s)] if "H" in s else np.nan))
            else:
                rows.append(dict(base_row, method="BAY", sub="AR1-1", error=bay_err))
    return rows


def main(set_name):
    wd = pd.read_parquet(D / "weather_daily.parquet")
    daily = pd.read_parquet(D / ("daily_main.parquet" if set_name == "main" else "daily_ext.parquet"))
    jobs = []
    for i, bid in enumerate(daily.columns):
        site = META.loc[bid, "site_id"]
        jobs.append((i, bid, daily[bid], wd[site].reindex(daily.index), set_name))
    with Pool(max(1, min(8, len(jobs)))) as pool:
        res = pool.map(run_building, jobs, chunksize=1)
    out = pd.DataFrame([r for rr in res for r in rr])
    fn = "intervals_by_building.csv" if set_name == "main" else "intervals_ext.csv"
    out.to_csv(S0 / fn, index=False, float_format="%.6g")
    print(fn, out.shape)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main")
