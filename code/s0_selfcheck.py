"""N01 S0 — tự kiểm: (1) chạy lại B3 từ cache, so từng số; (2) 5 toà ngẫu nhiên: baseline vs thực đo 2017;
(3) tính tay FSU ASHRAE-14 cho 1 toà ngẫu nhiên (độc lập với s0_core) so với code."""
import pathlib, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
import s0_run as R, s0_core as C

S0 = R.S0; SEED_CHECK = 20261132
out = []


def check_reproduce():
    old = pd.read_csv(S0 / "intervals_by_building.csv")
    wd = pd.read_parquet(R.D / "weather_daily.parquet"); daily = pd.read_parquet(R.D / "daily_main.parquet")
    rows = []
    for i, bid in enumerate(daily.columns):
        rows += R.run_building((i, bid, daily[bid], wd[R.META.loc[bid, "site_id"]].reindex(daily.index), "main"))
    new = pd.DataFrame(rows)
    tmp = S0 / "_selfcheck_rerun.csv"; new.to_csv(tmp, index=False, float_format="%.6g")
    new = pd.read_csv(tmp); tmp.unlink()
    num = [c for c in old.columns if old[c].dtype.kind == "f"]
    same_shape = old.shape == new.shape
    maxdiff = max(float(np.nanmax(np.abs(old[c].values - new[c].values))) if old[c].notna().any() else 0.0 for c in num)
    eq_bool = all((old[c] == new[c]).all() for c in ["contains0", "claim"])
    out.append(f"(1) Tái lập B3: shape khớp = {same_shape}; chênh lệch tuyệt đối lớn nhất trên {len(num)} cột số = {maxdiff:.3g}; contains0/claim khớp = {eq_bool}")


def plot5():
    rng = np.random.default_rng(SEED_CHECK)
    daily = pd.read_parquet(R.D / "daily_main.parquet"); wd = pd.read_parquet(R.D / "weather_daily.parquet")
    pick = sorted(rng.choice(daily.columns, 5, replace=False))
    fig, axs = plt.subplots(5, 1, figsize=(10, 12))
    for ax, bid in zip(axs, pick):
        site = R.META.loc[bid, "site_id"]
        df = pd.DataFrame({"E": daily[bid], "T": wd[site].reindex(daily.index)}).dropna()
        b = df.loc["2016"]; o = df.loc["2017"]
        sel = C.select_model(b["T"].values, b.index.dayofweek.values, b.E.values)
        X = C.design(b["T"].values, b.index.dayofweek.values, sel["struct"], sel["th"], sel["tc"])
        beta, *_ = np.linalg.lstsq(X, b.E.values, rcond=None)
        Xo = C.design(o["T"].values, o.index.dayofweek.values, sel["struct"], sel["th"], sel["tc"])
        ax.plot(df.index, df.E, lw=0.6, c="0.4", label="thực đo")
        ax.plot(b.index, X @ beta, lw=0.6, c="C0", label="fit baseline 2016")
        ax.plot(o.index, Xo @ beta, lw=0.6, c="C3", label="dự báo 2017 (counterfactual)")
        r = (o.E.sum() - (Xo @ beta).sum()) / o.E.sum() * 100
        ax.set_title(f"{bid} — {sel['struct']} θh={sel['th']} θc={sel['tc']} — 2017 thực đo − dự báo = {r:+.1f} %", fontsize=9)
        ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout(); fig.savefig(S0 / "selfcheck_5buildings.png", dpi=110); plt.close(fig)
    out.append(f"(2) 5 toà vẽ: {', '.join(pick)} → selfcheck_5buildings.png")


def hand_fsu():
    rng = np.random.default_rng(SEED_CHECK + 1)
    daily = pd.read_parquet(R.D / "daily_main.parquet"); wd = pd.read_parquet(R.D / "weather_daily.parquet")
    bid = rng.choice(daily.columns)
    site = R.META.loc[bid, "site_id"]
    df = pd.DataFrame({"E": daily[bid], "T": wd[site].reindex(daily.index)}).dropna()
    old = pd.read_csv(S0 / "intervals_by_building.csv")
    row = old[(old.building_id == bid) & (old.variant == "main") & (old.method == "ASH") & (old["sub"] == "t") & (old.period_m == 12)].iloc[0]
    # tính tay — không gọi s0_core: dựng lại X bằng tay theo cấu trúc đã chọn
    b = df.loc["2016"]; o = df.loc["2017"]
    th, tc, s = row.theta_h, row.theta_c, row.struct
    def X_of(d):
        cols = [pd.get_dummies(d.index.dayofweek).reindex(columns=range(7), fill_value=0).values.astype(float)]
        if "H" in s: cols.append(np.clip(th - d["T"].values, 0, None)[:, None])
        if "C" in s: cols.append(np.clip(d["T"].values - tc, 0, None)[:, None])
        return np.hstack(cols)
    Xb, Xo = X_of(b), X_of(o)
    beta = np.linalg.solve(Xb.T @ Xb, Xb.T @ b.E.values)
    e = b.E.values - Xb @ beta
    n = len(e); p = Xb.shape[1] + ("H" in s) + ("C" in s); m = len(o)
    sig = np.sqrt((e ** 2).sum() / (n - p))
    rho = n * (e[:-1] * e[1:]).sum() / ((n - 1) * (e ** 2).sum())
    n1 = n * (1 - rho) / (1 + rho)
    Ehat = (Xo @ beta).sum()
    dE = 1.26 * (Ehat / m) / b.E.mean() * sig * np.sqrt(n / n1 * (1 + 2 / n1) * m)
    hw = stats.t.ppf(0.975, n - p) * dE
    S = Ehat - o.E.sum()
    code_hw = (row.upper - row.lower) / 2
    rel = abs(hw - code_hw) / code_hw
    out.append(f"(3) FSU tay — {bid} ({s}, θh={th}, θc={tc}): n={n}, p={p}, m={m}, σ̂={sig:.4g}, ρ={rho:.4f}, n′={n1:.2f}, "
               f"Ŝ tay={S:.6g} vs code={row.savings:.6g}; nửa khoảng tay={hw:.6g} vs code={code_hw:.6g} (lệch tương đối {rel:.2e})")


if __name__ == "__main__":
    check_reproduce(); plot5(); hand_fsu()
    txt = "\n".join(out); print(txt)
    (S0 / "SELFCHECK_S0.txt").write_text(txt, encoding="utf-8")
