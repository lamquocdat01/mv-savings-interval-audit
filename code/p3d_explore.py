"""N01 P3d — độ nhạy theo mô hình baseline (exploratory, post-review, second round). CHỈ 9 site khám phá BDG2.
Đặc tả ghi trước: P3/explore_r3/EXPLORE_R3_NOTE.md mục A (sha256 f1a49116… ở EXPLORE_R3_NOTE_prerun.sha256).
python p3d_explore.py check   → kiểm cài đặt (A2: Bayes tổng quát = s0_core khi F = ngày trong tuần)
python p3d_explore.py fit     → _data/N01/p3d_intervals.csv.gz
python p3d_explore.py summ    → P3/explore_r3/model_sens.csv, model_sens_by_site.csv
"""
import sys, json, time, numpy as np, pandas as pd
from multiprocessing import Pool
from scipy import stats
import holidays
import p1_common as U
import s0_core as C
import p3d_core as G

OUT = U.ROOT / "P3" / "explore_r3"
CACHE = U.D / "p3d_intervals.csv.gz"
SEED = 20261202; LEV = 0.95; PERIODS = (3, 6, 12)
HDR = "# EXPLORATORY, POST-REVIEW SECOND ROUND (P3d N01, 01-12-2026) — chỉ 9 site khám phá BDG2; không phải kết quả xác nhận\n"
HOL = {"Bear": ("US", None), "Eagle": ("US", None), "Fox": ("US", None), "Hog": ("US", None), "Peacock": ("US", None), "Rat": ("US", None),
       "Moose": ("CA", "ON"), "Robin": ("GB", "ENG"), "Wolf": ("IE", None)}


def logread(what, cols):
    with open(OUT / "read_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), what=what, n=len(cols), sites=sorted({U.site_of(c) for c in cols})), ensure_ascii=False) + "\n")


def wcsv(df, name):
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        f.write(HDR); df.to_csv(f, index=False, float_format="%.5f")
    print("→", name, len(df), "dòng")


def holiday_dates(site):
    c, sub = HOL[site]
    h = holidays.country_holidays(c, subdiv=sub, years=[2016, 2017]) if sub else holidays.country_holidays(c, years=[2016, 2017])
    return pd.DatetimeIndex(sorted(pd.Timestamp(d) for d in h.keys()))


def hourly_temp():
    w = pd.read_csv(U.D / "weather.csv", parse_dates=["timestamp"])
    full = pd.date_range("2016-01-01", "2017-12-31 23:00", freq="h"); out, rows = {}, []
    for site in U.KHAM_PHA:
        t = w[w.site_id == site].drop_duplicates("timestamp").set_index("timestamp")["airTemperature"].reindex(full)
        t1 = U.interp_short(t, 6); t2 = t1.interpolate(limit_direction="both")
        rows.append(dict(site_id=site, hours_missing=int(t.isna().sum()), hours_filled_le6=int(t.isna().sum() - t1.isna().sum()), hours_filled_long=int(t1.isna().sum())))
        out[site] = t2.values
    return out, full, pd.DataFrame(rows)


def F_cal(idx, hol):
    """7 ngày trong tuần + ngày lễ + 11 tháng (tháng 1 mốc)."""
    D = C.dow_matrix(idx.dayofweek.values)
    Hc = idx.normalize().isin(hol).astype(float)[:, None]
    Mo = np.zeros((len(idx), 11)); mo = idx.month.values
    Mo[mo > 1, mo[mo > 1] - 2] = 1.0
    return np.hstack([D, Hc, Mo])


def rep_end(ry, per):
    return (pd.Timestamp(f"{ry}-01-01") + pd.DateOffset(months=per) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")


def _job(a):
    i, bid, Ed, Td, Eh_raw, Th, hidx, hol = a
    site = U.site_of(bid); rows = []
    # chuỗi giờ L2 (như p1_g1.prep rule L2)
    v = pd.Series(Eh_raw.astype(float), index=hidx)
    v = v.mask(U.flat_run_mask(v.values, 24) | (v.values == 0) | (v.values < 0)); v = U.interp_short(v, 2)
    hT = pd.Series(Th, index=hidx)
    df = pd.DataFrame({"E": Ed, "T": Td})
    for di, (by, ry, dr) in enumerate(((2016, 2017, "forward"), (2017, 2016, "reverse"))):
        base = df.loc[f"{by}-01-01":f"{by}-12-31"].dropna()
        y, Tb, n = base.E.values.astype(float), base["T"].values.astype(float), len(base); Ebar = y.mean()
        # ---------------- M-CAL ----------------
        try:
            Fb = F_cal(base.index, hol); keepF = np.abs(Fb).sum(0) > 0; Fb = Fb[:, keepF]
            sel = G.select_model_g(Tb, Fb, y); s, th, tc, p = sel["struct"], sel["th"], sel["tc"], sel["p"]
            X = G.design_g(Fb, Tb, s, th, tc); b, r, sse = C.ols(X, y); nf = X.shape[1]
            sigma = np.sqrt(sse / (n - p)); rho = C.acf1(r); L = int(np.floor(n ** 0.25))
            Om, phi = G.nw_prep(X, r, L, nf); qn = stats.t.ppf(0.975, n - nf)
            try: fit = G.bayes_fit_g(Fb, Tb, y / Ebar, s, th, tc); berr = ""
            except Exception as e: fit = None; berr = str(e)[:80]
            com = dict(building_id=bid, site_id=site, model="M-CAL", direction=dr, base_year=by, struct=s, n_base=n, p=p, rho_hat=rho,
                       cv_rmse_pct=sigma / Ebar * 100, cv_daily_pct=sigma / Ebar * 100, has_holiday=bool(keepF[7]))
            for per in PERIODS:
                ob = df.loc[f"{ry}-01-01":rep_end(ry, per)].dropna()
                To, Eo = ob["T"].values.astype(float), ob.E.values.astype(float); m = len(Eo); Eact = Eo.sum()
                Fo = F_cal(ob.index, hol)[:, keepF]; Xo = G.design_g(Fo, To, s, th, tc); Ehat = float((Xo @ b).sum()); S = Ehat - Eact
                br = dict(com, period_m=per, m_obs=m, E_actual=Eact, E_pred=Ehat)
                hw, q, _ = C.ashrae_halfwidth(sigma, rho, n, m, Ehat / m, Ebar, p, "t")
                rows.append(dict(br, method="ASH", q=q, **C.interval_metrics(S, S - hw, S + hw, Eact, q=q)))
                pa, re = G.nw_eval(Om, phi, Xo); hw = qn * np.sqrt(max(pa + re, 0))
                rows.append(dict(br, method="NW", q=qn, **C.interval_metrics(S, S - hw, S + hw, Eact, q=qn)))
                if fit is not None:
                    rng = np.random.default_rng(SEED + i * 100 + di * 10 + per)
                    Sb = G.bayes_totals_g(fit, Fo, To, s, U.NSAMP, rng) * Ebar - Eact; lo, hi = np.percentile(Sb, [2.5, 97.5])
                    rows.append(dict(br, method="BAY", q=1.959964, flag_nonpd=fit["flag_nonpd"], **C.interval_metrics(float(Sb.mean()), lo, hi, Eact, q=1.959964)))
                else:
                    rows.append(dict(br, method="BAY", error=berr))
        except Exception as e:
            rows.append(dict(building_id=bid, site_id=site, model="M-CAL", direction=dr, error=str(e)[:120]))
        # ---------------- M-TOWT ----------------
        try:
            bd = base.index
            hb = v[v.index.normalize().isin(bd)]; assert hb.notna().all() and len(hb) == 24 * n, "giờ baseline thiếu"
            yb = hb.values; tb = hT.reindex(hb.index).values; towb = hb.index.dayofweek.values * 24 + hb.index.hour.values
            occ = G.occupancy(towb, tb, yb); Xf = G.towt_design(towb, tb, occ); keep = G.towt_columns(Xf, occ[towb]); Xb = Xf[:, keep]
            bh, *_ = np.linalg.lstsq(Xb, yb, rcond=None); rh = yb - Xb @ bh; nh = len(yb); ph = int(np.linalg.matrix_rank(Xb))
            sig_h = np.sqrt(rh @ rh / (nh - ph)); rho_h = C.acf1(rh); Ebar_h = yb.mean(); Lh = int(np.floor(nh ** 0.25))
            Omh, phih = G.nw_prep(Xb, rh, Lh, ph); qh = stats.t.ppf(0.975, nh - ph)
            rd = pd.Series(rh, index=hb.index).groupby(hb.index.normalize()).sum().values; nd = len(rd)
            sig_d = np.sqrt(rd @ rd / (nd - 1)); rho_d = C.acf1(rd); Ebar_d = y.mean(); Ld = int(np.floor(nd ** 0.25)); qd = stats.t.ppf(0.975, nd - 1)
            assert nd == n
            com = dict(building_id=bid, site_id=site, direction=dr, base_year=by, n_base=n, n_base_h=nh, p=ph, n_occ_tow=int(occ.sum()),
                       cv_rmse_pct=sig_h / Ebar_h * 100, cv_daily_pct=sig_d / Ebar_d * 100, rho_hat=rho_h, rho_daily=rho_d)
            for per in PERIODS:
                od = df.loc[f"{ry}-01-01":rep_end(ry, per)].dropna().index
                ho = v[v.index.normalize().isin(od)]; assert ho.notna().all() and len(ho) == 24 * len(od), "giờ báo cáo thiếu"
                to = hT.reindex(ho.index).values; towo = ho.index.dayofweek.values * 24 + ho.index.hour.values
                Xo = G.towt_design(towo, to, occ)[:, keep]; Ehat = float((Xo @ bh).sum()); Eact = float(ho.values.sum()); S = Ehat - Eact
                mh, md = len(ho), len(od); pa, re = G.nw_eval(Omh, phih, Xo)
                brh = dict(com, model="M-TOWT-h", period_m=per, m_obs=mh, E_actual=Eact, E_pred=Ehat)
                hw, q, _ = C.ashrae_halfwidth(sig_h, rho_h, nh, mh, Ehat / mh, Ebar_h, ph, "t")
                rows.append(dict(brh, method="ASH", q=q, **C.interval_metrics(S, S - hw, S + hw, Eact, q=q)))
                hw = qh * np.sqrt(max(pa + re, 0))
                rows.append(dict(brh, method="NW", q=qh, **C.interval_metrics(S, S - hw, S + hw, Eact, q=qh)))
                brd = dict(com, model="M-TOWT-d", period_m=per, m_obs=md, E_actual=Eact, E_pred=Ehat)
                hw, q, _ = C.ashrae_halfwidth(sig_d, rho_d, nd, md, Ehat / md, Ebar_d, 1, "t")
                rows.append(dict(brd, method="ASH", q=q, **C.interval_metrics(S, S - hw, S + hw, Eact, q=q)))
                hw = qd * np.sqrt(max(pa + G.resid_nw(rd, md, Ld, 1), 0))
                rows.append(dict(brd, method="NW", q=qd, **C.interval_metrics(S, S - hw, S + hw, Eact, q=qd)))
        except Exception as e:
            rows.append(dict(building_id=bid, site_id=site, model="M-TOWT", direction=dr, error=str(e)[:120]))
    return rows


def load():
    d = pd.read_parquet(U.D / "p1_daily_raw_L2.parquet"); ids = sorted(d.columns); U.assert_kham_pha(ids); logread("p1_daily_raw_L2", ids)
    wd = pd.read_parquet(U.D / "weather_daily.parquet")
    h = pd.read_parquet(U.D / "bdg2_raw" / "raw_khampha.parquet")[ids]; U.assert_kham_pha(list(h.columns)); logread("raw_khampha_hourly", ids)
    th, full, tlog = hourly_temp(); assert (h.index == full).all()
    hol = {s: holiday_dates(s) for s in U.KHAM_PHA}
    jobs = [(i, b, d[b], wd[U.site_of(b)].reindex(d.index), h[b].values, th[U.site_of(b)], full, hol[U.site_of(b)]) for i, b in enumerate(ids)]
    return jobs, tlog, hol


def check():
    d = pd.read_parquet(U.D / "p1_daily_raw_L2.parquet"); wd = pd.read_parquet(U.D / "weather_daily.parquet")
    ids = sorted(d.columns)[::300][:3]; U.assert_kham_pha(ids); logread("check_bayes_equiv", ids)
    for b in ids:
        df = pd.DataFrame({"E": d[b], "T": wd[U.site_of(b)].reindex(d.index)}).loc["2016"].dropna()
        y, T, dow = df.E.values, df["T"].values, df.index.dayofweek.values; F = C.dow_matrix(dow)
        s0 = C.select_model(T, dow, y); s1 = G.select_model_g(T, F, y)
        assert (s0["struct"], s0["p"]) == (s1["struct"], s1["p"]) and np.isclose(s0["bic"], s1["bic"]), (s0, s1)
        f0 = C.bayes_fit(T, dow, y / y.mean(), s0["struct"], s0["th"], s0["tc"]); f1 = G.bayes_fit_g(F, T, y / y.mean(), s1["struct"], s1["th"], s1["tc"])
        rel = np.max(np.abs(f0["kappa"] - f1["kappa"]) / np.maximum(np.abs(f0["kappa"]), 1e-8))
        T2 = wd[U.site_of(b)].reindex(d.index).loc["2017-01-01":"2017-12-31"].values; T2 = T2[~np.isnan(T2)]; dw2 = pd.date_range("2017-01-01", periods=len(T2)).dayofweek.values
        t0 = C.bayes_totals(f0, T2, dw2, s0["struct"], 2000, np.random.default_rng(1)); t1 = G.bayes_totals_g(f1, C.dow_matrix(dw2), T2, s1["struct"], 2000, np.random.default_rng(1))
        print(b, s0["struct"], "max rel Δκ =", f"{rel:.2e}", "| max rel Δtotals =", f"{np.max(np.abs(t0 - t1) / np.abs(t0)):.2e}", "PASS" if rel <= 1e-6 else "FAIL")
    for s in U.KHAM_PHA:
        print(s, HOL[s], len(holiday_dates(s)), "ngày lễ 2016–2017")


def fit():
    jobs, tlog, hol = load(); wcsv(tlog, "towt_temp_fill.csv"); t0 = time.time()
    with Pool(8) as p: res = p.map(_job, jobs, chunksize=2)
    out = pd.DataFrame([r for rr in res for r in rr]); out.to_csv(CACHE, index=False, float_format="%.6g")
    print("fit xong", round(time.time() - t0), "s;", len(out), "dòng; lỗi:", int(out.get("error", pd.Series(dtype=object)).notna().sum()))


def m0_rows():
    x = pd.read_csv(U.D / "p1_intervals_raw_L2.csv"); U.assert_kham_pha(list(x.building_id.unique())); logread("p1_intervals_raw_L2 (M0)", list(x.building_id.unique()))
    x = x[x.method.isin(["ASH", "NW", "BAY"])].copy(); x["model"] = "M0"; x["cv_daily_pct"] = x.cv_rmse_pct
    return x


def summ():
    x = pd.read_csv(CACHE); err = x[x.get("error").notna()] if "error" in x else x.iloc[:0]
    ok = x[x.get("error").isna()] if "error" in x else x
    ok = pd.concat([m0_rows(), ok], ignore_index=True)
    ok["c"] = (ok.lower + ok.upper) / 2; ok["h"] = (ok.upper - ok.lower) / 2; ok["score"] = ok.c.abs() / ok.h
    rows, srows = [], []
    for (mo, me, dr, per), g in ok.groupby(["model", "method", "direction", "period_m"]):
        k = int(g.contains0.sum()); n = len(g); lo, hi = U.wilson(k, n)
        nerr = int(((err.get("model") == mo) & (err.get("direction") == dr) & ((err.get("method") == me) | err.get("method", pd.Series(index=err.index, dtype=object)).isna())).sum()) if len(err) else 0
        r = dict(model=mo, method=me, direction=dr, period_m=per, n=n, n_errors=nerr, coverage=k / n, wilson_lo=lo, wilson_hi=hi,
                 false_claim=g.claim.mean(), z_abs_median=g.z_norm.abs().median())
        if per == 12:
            q = U.conformal_q(g.score.values, LEV); mc = q * g.h / g.E_actual * 100
            r.update(cv_median_pct=g.cv_rmse_pct.median(), cv_daily_median_pct=g.cv_daily_pct.median(), qhat_pooled=q,
                     minclaim_pooled_median_pct=mc.median(), minclaim_pooled_q25_pct=mc.quantile(.25), minclaim_pooled_q75_pct=mc.quantile(.75))
            K = 0; N = 0; mcl = []; covs = []
            for s in U.KHAM_PHA:
                tr, te = g[g.site_id != s], g[g.site_id == s]
                if len(te) == 0: continue
                qs = U.conformal_q(tr.score.values, LEV); kc = int((te.score <= qs).sum()); K += kc; N += len(te)
                mm = qs * te.h / te.E_actual * 100; mcl += list(mm); covs.append(kc / len(te))
                srows.append(dict(model=mo, method=me, direction=dr, site_id=s, n=len(te), coverage_nominal=te.contains0.mean(), qhat_loso=qs, coverage_cal=kc / len(te),
                                  minclaim_median_pct=mm.median()))
            lo2, hi2 = U.wilson(K, N)
            r.update(loso_coverage_cal=K / N, loso_wilson_lo=lo2, loso_wilson_hi=hi2, loso_site_min=min(covs), loso_site_max=max(covs),
                     minclaim_loso_median_pct=np.median(mcl), minclaim_loso_q25_pct=np.quantile(mcl, .25), minclaim_loso_q75_pct=np.quantile(mcl, .75))
        rows.append(r)
    t = pd.DataFrame(rows); wcsv(t, "model_sens.csv"); wcsv(pd.DataFrame(srows), "model_sens_by_site.csv")
    if len(err): err.to_csv(OUT / "model_sens_errors.csv", index=False)
    v = t[t.period_m == 12].pivot_table(index=["model", "method"], columns="direction", values=["coverage", "qhat_pooled", "minclaim_loso_median_pct", "loso_coverage_cal"])
    print(v.round(3).to_string())
    print(t[t.period_m == 12][["model", "method", "direction", "n", "n_errors", "cv_median_pct", "cv_daily_median_pct", "z_abs_median"]].round(2).to_string())


def width():
    """Mô tả thêm (sau khi xem bảng chính): trung vị |Ŝ|/E và nửa độ rộng h/E theo mô hình, ASH, 12 tháng. Không fit lại."""
    x = pd.read_csv(CACHE); m = m0_rows(); a = pd.concat([m[m.method == "ASH"], x[x.method == "ASH"]]); a = a[a.period_m == 12].copy()
    a["abs_savings_pct"] = a.savings.abs() / a.E_actual * 100; a["half_width_pct"] = (a.upper - a.lower) / 2 / a.E_actual * 100
    wcsv(a.groupby(["model", "direction"], as_index=False)[["abs_savings_pct", "half_width_pct"]].median(), "model_sens_width.csv")


if __name__ == "__main__":
    dict(check=check, fit=fit, summ=summ, width=width)[sys.argv[1]]()
