"""N01 P1 — tiện ích chung (KHÁM PHÁ). Dùng lại s0_core (không sửa). Theo P1/DESIGN_P1_N01.md."""
import pathlib, numpy as np, pandas as pd
from scipy import stats
import s0_core as C

D = pathlib.Path(r"D:/NEW60/_data/N01")
BDG = pathlib.Path(r"D:/NEW60/_data/verify/bdg2")
ROOT = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit")
P1 = ROOT / "P1"; P0 = ROOT / "P0"
META = pd.read_csv(BDG / "metadata.csv").set_index("building_id")
SPLIT = pd.read_csv(P0 / "SITE_SPLIT_N01.csv")
KHAM_PHA = sorted(SPLIT[SPLIT.role == "kham_pha"].site_id)
GIU_KIN = sorted(SPLIT[SPLIT.role == "giu_kin"].site_id)
SEED = 20261130; NSAMP = 10000; ALPHA = 0.05
PRIMARY = {("ASH", "t"), ("NW", "NW"), ("BAY", "AR1-1")}
HEADER = "# KHÁM PHÁ (P1 N01, 9 site kham_pha) — placebo M&V, không phải kết quả xác nhận\n"


def site_of(bid):
    return bid.split("_")[0]


def assert_kham_pha(cols):
    bad = [c for c in cols if site_of(c) not in KHAM_PHA]
    assert not bad, f"cột ngoài site khám phá: {bad[:5]}"


def wilson(k, n, z=1.959964):
    if n == 0: return np.nan, np.nan
    p = k / n; d = 1 + z ** 2 / n
    c = (p + z ** 2 / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / d
    return c - h, c + h


def conformal_q(scores, level):
    s = np.sort(np.asarray(scores)); n = len(s); k = int(np.ceil((n + 1) * level))
    return s[k - 1] if 1 <= k <= n else (np.inf if k > n else s[0])


def interp_short(s, maxgap):
    isna = s.isna()
    if not isna.any(): return s
    grp = (isna != isna.shift()).cumsum(); runlen = isna.groupby(grp).transform("sum")
    filled = s.interpolate(method="linear", limit_area="inside")
    return s.where(~(isna & (runlen <= maxgap)), filled)


def daily_energy(s):
    s = interp_short(s, 2); g = s.groupby(s.index.normalize())
    out = g.sum(min_count=24); out[g.count() < 24] = np.nan
    return out


def flat_run_mask(v, min_len):
    """True ở các giờ thuộc đoạn cùng giá trị dài > min_len giờ (NaN cắt đoạn)."""
    v = np.asarray(v, float); n = len(v); mask = np.zeros(n, bool)
    same = np.r_[False, v[1:] == v[:-1]]
    i = 0
    while i < n:
        if i + 1 < n and same[i + 1]:
            j = i + 1
            while j + 1 < n and same[j + 1]: j += 1
            if j - i + 1 > min_len: mask[i:j + 1] = True
            i = j + 1
        else:
            i += 1
    return mask


def max_flat_run(v):
    v = np.asarray(v, float); same = (v[1:] == v[:-1])
    if not same.any(): return 1
    d = np.diff(np.concatenate(([0], same.astype(int), [0]))); s, e = np.where(d == 1)[0], np.where(d == -1)[0]
    return int((e - s).max() + 1)


def fit_direction(bid, E, T, base_year, rep_year, seed_off, periods=(3, 6, 12), use_bay=True):
    """Fit baseline năm base_year, khoảng savings cho kỳ 3/6/12 tháng từ 01-01 rep_year. Trả list dict."""
    df = pd.DataFrame({"E": E, "T": T})
    base = df.loc[f"{base_year}-01-01":f"{base_year}-12-31"].dropna()
    y, Tb, dow = base.E.values.astype(float), base["T"].values.astype(float), base.index.dayofweek.values
    n = len(y); Ebar = y.mean()
    sel = C.select_model(Tb, dow, y, True); s, th, tc = sel["struct"], sel["th"], sel["tc"]
    X = C.design(Tb, dow, s, th, tc); b, r, sse = C.ols(X, y); p, nf = sel["p"], X.shape[1]
    sigma = np.sqrt(sse / (n - p)); rho = C.acf1(r); L = int(np.floor(n ** 0.25))
    fit = None
    if use_bay:
        try: fit = C.bayes_fit(Tb, dow, y / Ebar, s, th, tc, True)
        except Exception: fit = None
    common = dict(building_id=bid, site_id=site_of(bid), base_year=base_year, rep_year=rep_year, struct=s, n_base=n,
                  rho_hat=rho, cv_rmse_pct=sigma / Ebar * 100, nmbe_pct=r.sum() / ((n - p) * Ebar) * 100, p=p)
    rows = []
    for per in periods:
        end = (pd.Timestamp(f"{rep_year}-01-01") + pd.DateOffset(months=per) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        ob = df.loc[f"{rep_year}-01-01":end].dropna()
        To, do, Eo = ob["T"].values.astype(float), ob.index.dayofweek.values, ob.E.values.astype(float)
        m = len(Eo); Eact = Eo.sum(); Xo = C.design(To, do, s, th, tc); Ehat = float((Xo @ b).sum()); S = Ehat - Eact
        br = dict(common, period_m=per, m_obs=m, E_actual=Eact, E_pred=Ehat)
        hw, q, nprime = C.ashrae_halfwidth(sigma, rho, n, m, Ehat / m, Ebar, p, "t")
        rows.append(dict(br, method="ASH", sub="t", q=q, nprime=nprime, **C.interval_metrics(S, S - hw, S + hw, Eact, q=q)))
        qn = stats.t.ppf(0.975, n - nf)
        hw = qn * np.sqrt(max(C.nw_var_total(X, r, Xo, L), 0))
        rows.append(dict(br, method="NW", sub="NW", q=qn, **C.interval_metrics(S, S - hw, S + hw, Eact, q=qn)))
        hw = qn * np.sqrt(C.ols_var_total(X, r, Xo))
        rows.append(dict(br, method="OLS_ref", sub="iid", q=qn, **C.interval_metrics(S, S - hw, S + hw, Eact, q=qn)))
        if fit is not None:
            rng = np.random.default_rng(SEED + seed_off + per * 1000000)
            Sb = C.bayes_totals(fit, To, do, s, NSAMP, rng) * Ebar - Eact
            lo, hi = np.percentile(Sb, [2.5, 97.5])
            rows.append(dict(br, method="BAY", sub="AR1-1", q=1.959964, **C.interval_metrics(float(Sb.mean()), lo, hi, Eact, q=1.959964)))
    return rows


def write_csv(df, path, **kw):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(HEADER); df.to_csv(f, index=False, **kw)


def read_csv(path, **kw):
    return pd.read_csv(path, comment=None, skiprows=1, **kw)
