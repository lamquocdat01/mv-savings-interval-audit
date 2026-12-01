"""N01 S0 — lõi mô hình + 3 phương pháp khoảng savings (PREREG §3–4).
Trang dẫn: Gondian 2026 (arXiv 2607.25382), file text _data/fulltext/Gondian_2026_*.txt.
"""
import numpy as np
from scipy import stats, optimize

TH_GRID = np.arange(5.0, 25.01, 0.5)   # θh ∈ [5,25]  (Gondian eq. 32 p.9)
TC_GRID = np.arange(10.0, 35.01, 0.5)  # θc ∈ [10,35]
MIN_HINGE_DAYS = 10                    # chi tiết cài đặt: hinge cần ≥ 10 ngày khác 0 ở baseline
STRUCTS = ("HC", "H", "C", "N")


def dow_matrix(dow, use_dow=True):
    if not use_dow:
        return np.ones((len(dow), 1))
    M = np.zeros((len(dow), 7)); M[np.arange(len(dow)), dow] = 1.0
    return M


def design(T, dow, struct, th, tc, use_dow=True):
    cols = [dow_matrix(dow, use_dow)]
    if "H" in struct: cols.append(np.maximum(th - T, 0.0)[:, None])
    if "C" in struct: cols.append(np.maximum(T - tc, 0.0)[:, None])
    return np.hstack(cols)


def n_theta(struct):
    return ("H" in struct) + ("C" in struct)


def acf1(e):
    """Gondian eq. (11)–(12) p.6."""
    n = len(e)
    return n * np.sum(e[:-1] * e[1:]) / ((n - 1) * np.sum(e ** 2))


def ols(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b
    return b, r, float(r @ r)


def select_model(T, dow, y, use_dow=True):
    """Lưới θ + chọn cấu trúc theo BIC (Gondian eq. 36 p.10) trên OLS."""
    n = len(y); best = None
    for s in STRUCTS:
        ths = TH_GRID if "H" in s else [np.nan]
        tcs = TC_GRID if "C" in s else [np.nan]
        sbest = None
        for th in ths:
            if "H" in s and (th - T > 0).sum() < MIN_HINGE_DAYS: continue
            for tc in tcs:
                if "C" in s and (T - tc > 0).sum() < MIN_HINGE_DAYS: continue
                if s == "HC" and th > tc: continue
                X = design(T, dow, s, th, tc, use_dow)
                b, r, sse = ols(X, y)
                if sbest is None or sse < sbest[0]:
                    sbest = (sse, th, tc)
        if sbest is None: continue
        sse, th, tc = sbest
        nf = (7 if use_dow else 1) + n_theta(s)
        k = nf + n_theta(s) + 1
        ll = -0.5 * n * (np.log(2 * np.pi * sse / n) + 1)
        bic = k * np.log(n) - 2 * ll
        if best is None or bic < best["bic"]:
            best = dict(struct=s, th=th, tc=tc, sse=sse, bic=bic, nf=nf, p=nf + n_theta(s))
    return best


# ---------------- ASHRAE-14 (Gondian eq. 17–18 p.7) ----------------
def ashrae_halfwidth(sigma, rho, n, m, Ebar_obs, Ebar_train, p, mult="t"):
    nprime = n * (1 - rho) / (1 + rho) if rho > 0 else float(n)
    d = 1.26 * (Ebar_obs / Ebar_train) * sigma * np.sqrt((n / nprime) * (1 + 2 / nprime) * m)
    if mult == "t": q = stats.t.ppf(0.975, n - p)
    elif mult == "z": q = 1.959964
    elif mult == "t_nprime": q = stats.t.ppf(0.975, max(nprime - p, 1.0))
    return q * d, q, nprime


# ---------------- Newey–West (Gondian eq. 20–23 p.7) ----------------
def nw_var_total(X, r, Xobs, L):
    n, nf = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    Xr = X * r[:, None]
    M = Xr.T @ Xr
    phi = np.zeros(L + 1)
    phi[0] = (r @ r) / (n - nf)   # l = 0: tổng đủ n (eq. 21 số hạng đầu)
    for l in range(1, L + 1):
        w = 1 - l / (L + 1)
        A = Xr[: n - L].T @ Xr[l: n - L + l]   # Σ_{i=1}^{n−L} ε_i ε_{i+l} x_i' x_{i+l}
        M += w * (A + A.T)
        phi[l] = w * np.sum(r[: n - L] * r[l: n - L + l]) / (n - nf)
    M *= n / (n - nf)
    Om = XtXi @ M @ XtXi
    s = Xobs.sum(0)
    m = Xobs.shape[0]
    resid_part = m * phi[0] + 2 * sum((m - l) * phi[l] for l in range(1, min(L, m - 1) + 1))
    return float(s @ Om @ s + resid_part)


def ols_var_total(X, r, Xobs):
    """OLS iid (Gondian eq. 10 p.5) — chỉ để tham chiếu."""
    n, nf = X.shape
    s2 = (r @ r) / (n - nf)
    s = Xobs.sum(0)
    return float(s2 * (s @ np.linalg.solve(X.T @ X, s) + Xobs.shape[0]))


# ---------------- Bayes AR(1)-1 + Laplace (Gondian §3.1–3.9 p.8–12) ----------------
def _pw(A, rho):
    """Prais–Winsten: hàng 1 × √(1−ρ²); hàng t: a_t − ρ a_{t−1}."""
    B = np.empty_like(A)
    B[0] = A[0] * np.sqrt(1 - rho ** 2)
    B[1:] = A[1:] - rho * A[:-1]
    return B


def log_prior_theta(struct, th, tc):
    lp = 0.0
    if "H" in struct:
        if not (5 < th < 25): return -np.inf
        lp += 2 * np.log(th - 5) + 2 * np.log(25 - th)
    if "C" in struct:
        if not (10 < tc < 35): return -np.inf
        lp += 2 * np.log(tc - 10) + 2 * np.log(35 - tc)
    if struct == "HC":
        lp -= 100 * max(th - tc, 0.0)   # lệch: chữ in là (θc−θh)+, lời văn là ép θh<θc
    return lp


def bayes_profile(T, dow, y, struct, th, tc, rho, use_dow=True):
    """Với θ, ρ cố định: MAP của β (prior phẳng) là GLS; σ′ tối ưu đóng."""
    X = design(T, dow, struct, th, tc, use_dow)
    Xs, ys = _pw(X, rho), _pw(y[:, None], rho)[:, 0]
    b, *_ = np.linalg.lstsq(Xs, ys, rcond=None)
    Q = float(np.sum((ys - Xs @ b) ** 2))
    n = len(y)
    return b, Q, n


def neg_logpost(kappa, T, dow, y, struct, rho, use_dow=True):
    """κ = [β..., θh?, θc?, u=log σ′]; trả −Lpost (eq. 28–32) theo tham số u (có Jacobian)."""
    nb = (7 if use_dow else 1) + n_theta(struct)
    b = kappa[:nb]; i = nb
    th = kappa[i] if "H" in struct else np.nan; i += "H" in struct
    tc = kappa[i] if "C" in struct else np.nan; i += "C" in struct
    u = kappa[i]; sp = np.exp(u)
    lpt = log_prior_theta(struct, th, tc)
    if not np.isfinite(lpt): return 1e30
    X = design(T, dow, struct, th, tc, use_dow)
    e = y - X @ b
    n = len(y)
    Q = (1 - rho ** 2) * e[0] ** 2 + np.sum((e[1:] - rho * e[:-1]) ** 2)
    ll = -n * u + 0.5 * np.log(1 - rho ** 2) - 0.5 * Q / sp ** 2          # eq. (29)
    lps = -np.log(sp / np.sqrt(1 - rho ** 2))                               # eq. (31): −log σ
    return -(ll + lps + lpt + u)                                            # + u: Jacobian σ′→u


def bayes_fit(T, dow, y, struct, th0, tc0, use_dow=True, rho_clip=0.99):
    def map_theta(rho, th_init, tc_init):
        idx = []
        x0 = []
        if "H" in struct: x0.append(np.clip(th_init, 5.25, 24.75))
        if "C" in struct: x0.append(np.clip(tc_init, 10.25, 34.75))
        def obj(v):
            th = v[0] if "H" in struct else np.nan
            tc = v[-1] if "C" in struct else np.nan
            lpt = log_prior_theta(struct, th, tc)
            if not np.isfinite(lpt): return 1e30
            b, Q, n = bayes_profile(T, dow, y, struct, th, tc, rho, use_dow)
            # σ′² tối ưu với −(n+1)log σ′ − Q/(2σ′²) (prior −log σ, tham số σ′) → Q/(n+1)
            s2 = Q / (n + 1)
            return -(-(n + 1) * 0.5 * np.log(s2) - 0.5 * Q / s2 + lpt)
        if len(x0) == 0:
            return np.nan, np.nan
        best = None
        # khởi đầu nhiều điểm quanh θ lưới để tránh cực trị địa phương của hinge
        for d in (0.0, -1.0, 1.0):
            xs = np.array(x0) + d
            res = optimize.minimize(obj, xs, method="Nelder-Mead",
                                    options=dict(xatol=1e-3, fatol=1e-9, maxiter=2000))
            if best is None or res.fun < best.fun: best = res
        v = best.x
        return (v[0] if "H" in struct else np.nan), (v[-1] if "C" in struct else np.nan)

    # bước 1: ρ = 0
    th1, tc1 = map_theta(0.0, th0, tc0) if n_theta(struct) else (np.nan, np.nan)
    b1, Q1, n = bayes_profile(T, dow, y, struct, th1, tc1, 0.0, use_dow)
    r1 = y - design(T, dow, struct, th1, tc1, use_dow) @ b1
    rho = float(np.clip(acf1(r1), -rho_clip, rho_clip)); flag_rho = abs(acf1(r1)) > rho_clip
    # bước 2: ρ cố định = ρ1 (AR(1)-1, Gondian §3.8 p.10–11)
    th2, tc2 = map_theta(rho, th1, tc1) if n_theta(struct) else (np.nan, np.nan)
    b2, Q2, n = bayes_profile(T, dow, y, struct, th2, tc2, rho, use_dow)
    s2 = Q2 / (n + 1)
    kap = list(b2)
    if "H" in struct: kap.append(th2)
    if "C" in struct: kap.append(tc2)
    kap.append(0.5 * np.log(s2))
    kap = np.array(kap)
    # tinh chỉnh MAP đầy đủ theo u (có Jacobian) — vài bước
    res = optimize.minimize(neg_logpost, kap, args=(T, dow, y, struct, rho, use_dow), method="Nelder-Mead",
                            options=dict(xatol=1e-6, fatol=1e-10, maxiter=4000))
    if res.fun < neg_logpost(kap, T, dow, y, struct, rho, use_dow): kap = res.x
    H = num_hessian(lambda k: neg_logpost(k, T, dow, y, struct, rho, use_dow), kap, struct, use_dow)
    w, V = np.linalg.eigh(0.5 * (H + H.T))
    flag_pd = bool((w <= 0).any())
    w = np.where(w <= 0, np.max(w) * 1e-8 + 1e-12, w)
    cov = (V / w) @ V.T
    return dict(kappa=kap, cov=cov, rho=rho, flag_rho=bool(flag_rho), flag_nonpd=flag_pd)


def num_hessian(f, x, struct, use_dow):
    k = len(x); H = np.zeros((k, k))
    nb = (7 if use_dow else 1) + n_theta(struct)
    h = np.array([1e-4 * max(abs(v), 1e-2) for v in x])
    for j in range(nb, nb + n_theta(struct)):
        h[j] = 0.05                                     # θ (°C)
    h[-1] = 1e-4                                        # u
    f0 = f(x)
    for i in range(k):
        for j in range(i, k):
            if i == j:
                e = np.zeros(k); e[i] = h[i]
                H[i, i] = (f(x + e) - 2 * f0 + f(x - e)) / h[i] ** 2
            else:
                ei = np.zeros(k); ei[i] = h[i]; ej = np.zeros(k); ej[j] = h[j]
                H[i, j] = H[j, i] = (f(x + ei + ej) - f(x + ei - ej) - f(x - ei + ej) + f(x - ei - ej)) / (4 * h[i] * h[j])
    return H


def bayes_totals(fit, T_obs, dow_obs, struct, nsamp, rng, use_dow=True):
    """§3.9 p.12: mẫu κ_i ~ N(κ*, H⁻¹); tổng f(κ_i; X_obs) + tổng nhiễu AR(1) dừng (ρ, σ′_i).
    Tổng m giá trị AR(1) dừng là Gauss với Var = σ²[m + 2Σ_{l<m}(m−l)ρ^l] — cùng phân phối với cộng chuỗi mô phỏng."""
    K = rng.multivariate_normal(fit["kappa"], fit["cov"], size=nsamp, method="eigh")
    nb = (7 if use_dow else 1) + n_theta(struct)
    B = K[:, :nb]; i = nb
    tot = np.zeros(nsamp)
    D = dow_matrix(dow_obs, use_dow)
    tot += (D.sum(0) @ B[:, :D.shape[1]].T)
    j = D.shape[1]
    if "H" in struct:
        th = K[:, i]; i += 1
        tot += B[:, j] * np.maximum(th[:, None] - T_obs[None, :], 0).sum(1); j += 1
    if "C" in struct:
        tc = K[:, i]; i += 1
        tot += B[:, j] * np.maximum(T_obs[None, :] - tc[:, None], 0).sum(1); j += 1
    sp = np.exp(K[:, i]); rho = fit["rho"]; m = len(T_obs)
    sig2 = sp ** 2 / (1 - rho ** 2)
    l = np.arange(1, m)
    vfac = m + 2 * np.sum((m - l) * rho ** l)
    tot += rng.standard_normal(nsamp) * np.sqrt(sig2 * vfac)
    return tot


def interval_metrics(S, lo, hi, Eact, alpha=0.05, q=None):
    width = hi - lo
    cover = bool(lo <= 0 <= hi)
    claim = bool(lo > 0)
    dist = lo if lo > 0 else (-hi if hi < 0 else 0.0)
    wink = (width + 2 / alpha * dist) / Eact * 100
    half = width / 2; centre = (lo + hi) / 2
    z = centre / (half / q) if q else np.nan
    return dict(savings=S, lower=lo, upper=hi, contains0=cover, claim=claim, winkler_pct=wink,
                width_pct=width / Eact * 100, z_norm=z)
