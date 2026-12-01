"""N01 P3d — lõi mô hình đối chứng (exploratory, post-review, second round).
Đặc tả: P3/explore_r3/EXPLORE_R3_NOTE.md mục A (sha256 ở EXPLORE_R3_NOTE_prerun.sha256).
- M-CAL: mô hình ngày của s0_core, phần cố định tổng quát F (ngày trong tuần + ngày lễ + tháng); Bayes AR(1)-1 tổng quát hoá.
- M-TOWT: time-of-week-and-temperature theo mô tả trong Touzani et al. 2019 (d.152–167).
Không sửa s0_core; các hàm ở đây sao chép logic của nó, chỉ thay ma trận thiết kế.
"""
import numpy as np
from scipy import optimize
import s0_core as C

# ======================= M-CAL (ngày) =======================
def design_g(F, T, struct, th, tc):
    cols = [F]
    if "H" in struct: cols.append(np.maximum(th - T, 0.0)[:, None])
    if "C" in struct: cols.append(np.maximum(T - tc, 0.0)[:, None])
    return np.hstack(cols)


def select_model_g(T, F, y):
    """Như C.select_model nhưng phần cố định là F (nf = số cột F)."""
    n = len(y); best = None; nf0 = F.shape[1]
    for s in C.STRUCTS:
        ths = C.TH_GRID if "H" in s else [np.nan]
        tcs = C.TC_GRID if "C" in s else [np.nan]
        sbest = None
        for th in ths:
            if "H" in s and (th - T > 0).sum() < C.MIN_HINGE_DAYS: continue
            for tc in tcs:
                if "C" in s and (T - tc > 0).sum() < C.MIN_HINGE_DAYS: continue
                if s == "HC" and th > tc: continue
                X = design_g(F, T, s, th, tc)
                b, r, sse = C.ols(X, y)
                if sbest is None or sse < sbest[0]: sbest = (sse, th, tc)
        if sbest is None: continue
        sse, th, tc = sbest
        nf = nf0 + C.n_theta(s); k = nf + C.n_theta(s) + 1
        ll = -0.5 * n * (np.log(2 * np.pi * sse / n) + 1)
        bic = k * np.log(n) - 2 * ll
        if best is None or bic < best["bic"]:
            best = dict(struct=s, th=th, tc=tc, sse=sse, bic=bic, nf=nf, p=nf + C.n_theta(s))
    return best


def _profile_g(F, T, y, struct, th, tc, rho):
    X = design_g(F, T, struct, th, tc)
    Xs, ys = C._pw(X, rho), C._pw(y[:, None], rho)[:, 0]
    b, *_ = np.linalg.lstsq(Xs, ys, rcond=None)
    return b, float(np.sum((ys - Xs @ b) ** 2)), len(y)


def neg_logpost_g(kappa, F, T, y, struct, rho):
    nb = F.shape[1] + C.n_theta(struct)
    b = kappa[:nb]; i = nb
    th = kappa[i] if "H" in struct else np.nan; i += "H" in struct
    tc = kappa[i] if "C" in struct else np.nan; i += "C" in struct
    u = kappa[i]; sp = np.exp(u)
    lpt = C.log_prior_theta(struct, th, tc)
    if not np.isfinite(lpt): return 1e30
    e = y - design_g(F, T, struct, th, tc) @ b
    n = len(y)
    Q = (1 - rho ** 2) * e[0] ** 2 + np.sum((e[1:] - rho * e[:-1]) ** 2)
    ll = -n * u + 0.5 * np.log(1 - rho ** 2) - 0.5 * Q / sp ** 2
    lps = -np.log(sp / np.sqrt(1 - rho ** 2))
    return -(ll + lps + lpt + u)


def num_hessian_g(f, x, nb, nth):
    k = len(x); H = np.zeros((k, k))
    h = np.array([1e-4 * max(abs(v), 1e-2) for v in x])
    for j in range(nb, nb + nth): h[j] = 0.05
    h[-1] = 1e-4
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


def bayes_fit_g(F, T, y, struct, th0, tc0, rho_clip=0.99):
    """Sao chép C.bayes_fit, thay design() bằng design_g(F, …)."""
    def map_theta(rho, th_init, tc_init):
        x0 = []
        if "H" in struct: x0.append(np.clip(th_init, 5.25, 24.75))
        if "C" in struct: x0.append(np.clip(tc_init, 10.25, 34.75))
        def obj(v):
            th = v[0] if "H" in struct else np.nan
            tc = v[-1] if "C" in struct else np.nan
            lpt = C.log_prior_theta(struct, th, tc)
            if not np.isfinite(lpt): return 1e30
            b, Q, n = _profile_g(F, T, y, struct, th, tc, rho)
            s2 = Q / (n + 1)
            return -(-(n + 1) * 0.5 * np.log(s2) - 0.5 * Q / s2 + lpt)
        if len(x0) == 0: return np.nan, np.nan
        best = None
        for d in (0.0, -1.0, 1.0):
            res = optimize.minimize(obj, np.array(x0) + d, method="Nelder-Mead", options=dict(xatol=1e-3, fatol=1e-9, maxiter=2000))
            if best is None or res.fun < best.fun: best = res
        v = best.x
        return (v[0] if "H" in struct else np.nan), (v[-1] if "C" in struct else np.nan)

    th1, tc1 = map_theta(0.0, th0, tc0) if C.n_theta(struct) else (np.nan, np.nan)
    b1, Q1, n = _profile_g(F, T, y, struct, th1, tc1, 0.0)
    r1 = y - design_g(F, T, struct, th1, tc1) @ b1
    a1 = C.acf1(r1); rho = float(np.clip(a1, -rho_clip, rho_clip))
    th2, tc2 = map_theta(rho, th1, tc1) if C.n_theta(struct) else (np.nan, np.nan)
    b2, Q2, n = _profile_g(F, T, y, struct, th2, tc2, rho)
    kap = list(b2)
    if "H" in struct: kap.append(th2)
    if "C" in struct: kap.append(tc2)
    kap.append(0.5 * np.log(Q2 / (n + 1))); kap = np.array(kap)
    f = lambda k: neg_logpost_g(k, F, T, y, struct, rho)
    res = optimize.minimize(f, kap, method="Nelder-Mead", options=dict(xatol=1e-6, fatol=1e-10, maxiter=4000))
    if res.fun < f(kap): kap = res.x
    nb = F.shape[1] + C.n_theta(struct)
    H = num_hessian_g(f, kap, nb, C.n_theta(struct))
    w, V = np.linalg.eigh(0.5 * (H + H.T))
    flag_pd = bool((w <= 0).any())
    w = np.where(w <= 0, np.max(w) * 1e-8 + 1e-12, w)
    return dict(kappa=kap, cov=(V / w) @ V.T, rho=rho, flag_rho=bool(abs(a1) > rho_clip), flag_nonpd=flag_pd)


def bayes_totals_g(fit, F_obs, T_obs, struct, nsamp, rng):
    K = rng.multivariate_normal(fit["kappa"], fit["cov"], size=nsamp, method="eigh")
    kf = F_obs.shape[1]; nb = kf + C.n_theta(struct)
    B = K[:, :nb]; i = nb
    tot = F_obs.sum(0) @ B[:, :kf].T
    j = kf
    if "H" in struct:
        th = K[:, i]; i += 1
        tot = tot + B[:, j] * np.maximum(th[:, None] - T_obs[None, :], 0).sum(1); j += 1
    if "C" in struct:
        tc = K[:, i]; i += 1
        tot = tot + B[:, j] * np.maximum(T_obs[None, :] - tc[:, None], 0).sum(1); j += 1
    sp = np.exp(K[:, i]); rho = fit["rho"]; m = len(T_obs)
    sig2 = sp ** 2 / (1 - rho ** 2)
    l = np.arange(1, m)
    vfac = m + 2 * np.sum((m - l) * rho ** l)
    return tot + rng.standard_normal(nsamp) * np.sqrt(sig2 * vfac)


# ======================= NW (pinv, tách hai phần) =======================
def nw_prep(X, r, L, dof):
    """Đúng công thức C.nw_var_total (chia cho n − dof), dùng pinv. Trả (Ω, φ) để tính cho nhiều kỳ."""
    n = X.shape[0]
    XtXi = np.linalg.pinv(X.T @ X)
    Xr = X * r[:, None]
    M = Xr.T @ Xr
    phi = np.zeros(L + 1)
    phi[0] = (r @ r) / (n - dof)
    for l in range(1, L + 1):
        w = 1 - l / (L + 1)
        A = Xr[: n - L].T @ Xr[l: n - L + l]
        M += w * (A + A.T)
        phi[l] = w * np.sum(r[: n - L] * r[l: n - L + l]) / (n - dof)
    M *= n / (n - dof)
    return XtXi @ M @ XtXi, phi


def nw_eval(Om, phi, Xobs):
    """Trả (phần tham số sᵀΩs, phần residual) như C.nw_var_total."""
    L = len(phi) - 1; s = Xobs.sum(0); m = Xobs.shape[0]
    res = m * phi[0] + 2 * sum((m - l) * phi[l] for l in range(1, min(L, m - 1) + 1))
    return float(s @ Om @ s), float(res)


def resid_nw(r, m, L, dof):
    """Phần residual của NW cho chuỗi residual r (Bartlett), chia cho (n − dof)."""
    n = len(r); phi = np.zeros(L + 1)
    phi[0] = (r @ r) / (n - dof)
    for l in range(1, L + 1):
        phi[l] = (1 - l / (L + 1)) * np.sum(r[: n - L] * r[l: n - L + l]) / (n - dof)
    return float(m * phi[0] + 2 * sum((m - l) * phi[l] for l in range(1, min(L, m - 1) + 1)))


# ======================= M-TOWT (giờ) =======================
KNOTS_F = np.array([45.0, 55.0, 65.0, 75.0, 85.0])
KNOTS_C = (KNOTS_F - 32) * 5 / 9
HDD_BASE_C = (50 - 32) * 5 / 9
CDD_BASE_C = (65 - 32) * 5 / 9


def temp_basis(T):
    """Tuyến tính từng khúc, liên tục, 6 thành phần (Mathieu 2011)."""
    B = KNOTS_C; out = np.zeros((len(T), 6))
    out[:, 0] = np.minimum(T, B[0])
    for j in range(1, 5):
        out[:, j] = np.clip(T - B[j - 1], 0, B[j] - B[j - 1])
    out[:, 5] = np.maximum(T - B[4], 0)
    return out


def occupancy(tow, T, y):
    """Giờ trong tuần occupied nếu > 50 % residual dương của hồi quy [1, HDD50, CDD65]."""
    Z = np.column_stack([np.ones(len(T)), np.maximum(HDD_BASE_C - T, 0), np.maximum(T - CDD_BASE_C, 0)])
    b, *_ = np.linalg.lstsq(Z, y, rcond=None); r = y - Z @ b
    occ = np.zeros(168, bool)
    for k in range(168):
        sel = tow == k
        if sel.any(): occ[k] = (r[sel] > 0).mean() > 0.5
    return occ


def towt_design(tow, T, occ):
    D = np.zeros((len(tow), 168)); D[np.arange(len(tow)), tow] = 1.0
    Bt = temp_basis(T); o = occ[tow].astype(float)[:, None]
    return np.hstack([D, Bt * o, Bt * (1 - o)])


def towt_columns(Xb, occ_rows):
    """Cột giữ lại: khác 0 trên baseline; cột nhiệt độ phải không hằng trong chế độ của nó (tránh trùng với tổng biến giờ)."""
    keep = np.abs(Xb).sum(0) > 0
    for j in range(168, 180):
        rows = occ_rows if j < 174 else ~occ_rows
        if keep[j] and (rows.sum() == 0 or np.ptp(Xb[rows, j]) < 1e-9): keep[j] = False
    return keep
