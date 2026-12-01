"""N01 P6 — tiện ích chung cho lần lặp lại GoiEner (dùng lại s0_core / p1_common, không chỉnh tham số).
- Điểm đủ điều kiện cho cặp năm (y0, y1): qua L2 ở mọi năm cần dùng; không tự phát điện (mã ∉ {rỗng, 0, 00}); tỉnh có trạm GHCN;
  không có mốc hợp đồng (contract_start_date / contract_end_date) nằm trong [01-01-y0, 31-12-y1].
- Bayes AR(1): NR chạy toàn bộ; HH chạy trên mẫu con: ký tự hex đầu của SHA-256(mã điểm) ∈ {0, 1, 2} (≈ 3/16).
- fit_range: sao chép p1_common.fit_direction nhưng baseline là khoảng ngày [b0, b1] (gộp nhiều năm, không biến năm). Với một năm, cho cùng kết quả.
"""
import hashlib, pathlib, numpy as np, pandas as pd
from scipy import stats
import p1_common as U
import s0_core as C

R1 = U.ROOT / "R1"; GD = pathlib.Path(r"D:/NEW60/_data/N01/goiener")
META = pathlib.Path(r"D:/NEW60/_data/N01/N01_candidates/goiener/metadata_v1.csv")
TEMP = pathlib.Path(r"D:/NEW60/_data/N01/goiener_weather/temp_daily_by_province.parquet")
METHODS = ["ASH", "NW", "BAY"]; LEV = 0.95


def bay_sub(user):
    return hashlib.sha256(user.encode()).hexdigest()[0] in "012"


def table():
    t = pd.read_csv(R1 / "goiener_l2_by_year.csv")
    m = pd.read_csv(META, dtype=str)[["user", "contract_start_date", "contract_end_date"]]
    t = t.merge(m, on="user", how="left")
    st = pd.read_csv(R1 / "goiener_weather_stations.csv"); has = set(st[st.station.fillna("") != ""].province)
    t["has_weather"] = t.province.isin(has)
    return t


def eligible(t, years, include_self=False):
    y0, y1 = min(years), max(years)
    ok = np.ones(len(t), bool)
    for y in years: ok &= t[f"L2_{y}"].astype(bool).values
    ok &= t.has_weather.values
    if not include_self: ok &= ~t.self_gen.astype(bool).values
    cs = pd.to_datetime(t.contract_start_date, errors="coerce"); ce = pd.to_datetime(t.contract_end_date, errors="coerce")
    lo, hi = pd.Timestamp(f"{y0}-01-01"), pd.Timestamp(f"{y1}-12-31")
    inside = ((cs > lo) & (cs <= hi)) | ((ce >= lo) & (ce < hi))
    ok &= ~inside.fillna(False).values
    return ok


def fit_range(bid, E, T, b0, b1, r0, use_bay, seed_off, per=12):
    """Như U.fit_direction (một kỳ), baseline [b0, b1], kỳ báo cáo per tháng từ r0."""
    df = pd.DataFrame({"E": E, "T": T})
    base = df.loc[b0:b1].dropna()
    y, Tb, dow = base.E.values.astype(float), base["T"].values.astype(float), base.index.dayofweek.values
    n = len(y); Ebar = y.mean()
    sel = C.select_model(Tb, dow, y, True); s, th, tc = sel["struct"], sel["th"], sel["tc"]
    X = C.design(Tb, dow, s, th, tc); b, r, sse = C.ols(X, y); p, nf = sel["p"], X.shape[1]
    sigma = np.sqrt(sse / (n - p)); rho = C.acf1(r); L = int(np.floor(n ** 0.25))
    fit = None
    if use_bay:
        try: fit = C.bayes_fit(Tb, dow, y / Ebar, s, th, tc, True)
        except Exception: fit = None
    common = dict(building_id=bid, base_start=b0, base_end=b1, struct=s, n_base=n, rho_hat=rho, cv_rmse_pct=sigma / Ebar * 100, p=p)
    end = (pd.Timestamp(r0) + pd.DateOffset(months=per) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    ob = df.loc[r0:end].dropna()
    To, do, Eo = ob["T"].values.astype(float), ob.index.dayofweek.values, ob.E.values.astype(float)
    m = len(Eo); Eact = Eo.sum(); Xo = C.design(To, do, s, th, tc); Ehat = float((Xo @ b).sum()); S = Ehat - Eact
    br = dict(common, period_m=per, m_obs=m, E_actual=Eact, E_pred=Ehat); rows = []
    hw, q, nprime = C.ashrae_halfwidth(sigma, rho, n, m, Ehat / m, Ebar, p, "t")
    rows.append(dict(br, method="ASH", q=q, **C.interval_metrics(S, S - hw, S + hw, Eact, q=q)))
    qn = stats.t.ppf(0.975, n - nf); hw = qn * np.sqrt(max(C.nw_var_total(X, r, Xo, L), 0))
    rows.append(dict(br, method="NW", q=qn, **C.interval_metrics(S, S - hw, S + hw, Eact, q=qn)))
    if fit is not None:
        rng = np.random.default_rng(U.SEED + seed_off + per * 1000000)
        Sb = C.bayes_totals(fit, To, do, s, U.NSAMP, rng) * Ebar - Eact; lo, hi = np.percentile(Sb, [2.5, 97.5])
        rows.append(dict(br, method="BAY", q=1.959964, **C.interval_metrics(float(Sb.mean()), lo, hi, Eact, q=1.959964)))
    return rows


def seed_of(user):
    return int(user[:6], 16)


def add_score(x):
    x = x.copy(); x["c"] = (x.lower + x.upper) / 2; x["h"] = (x.upper - x.lower) / 2; x["score"] = x.c.abs() / x.h
    return x


def cluster_boot_q(g, B=2000, seed=20261205):
    by = {p: g[g.province == p].score.values for p in g.province.unique()}; ps = list(by); rng = np.random.default_rng(seed)
    qs = [U.conformal_q(np.concatenate([by[p] for p in rng.choice(ps, len(ps), replace=True)]), LEV) for _ in range(B)]
    return float(np.percentile(qs, 2.5)), float(np.percentile(qs, 97.5))
