"""N01 S0 — độ nhạy thăm dò S2 (KHÔNG có trong prereg): bỏ ngày có E < 10 % trung vị ngày baseline (mất tín hiệu ghi 0) ở cả baseline và kỳ báo cáo."""
import numpy as np, pandas as pd
import s0_run as R, s0_summarize as SM
if __name__ == "__main__":
    wd = pd.read_parquet(R.D / "weather_daily.parquet"); daily = pd.read_parquet(R.D / "daily_main.parquet")
    rows, cnt = [], []
    for i, bid in enumerate(daily.columns):
        e = daily[bid].copy(); thr = 0.1 * e.loc["2016"].median()
        bad = e < thr; cnt.append(dict(building_id=bid, n_days_dropped_2016=int(bad.loc["2016"].sum()), n_days_dropped_2017=int(bad.loc["2017"].sum())))
        e[bad] = np.nan
        rr = R.run_building((i, bid, e, wd[R.META.loc[bid, "site_id"]].reindex(daily.index), "main"))
        rows += [dict(r, variant="S2_dropnearzero_" + r["variant"]) for r in rr if r["variant"] == "main"]
    x = pd.DataFrame(rows); x.to_csv(R.S0 / "intervals_sens_S2.csv", index=False, float_format="%.6g")
    pd.DataFrame(cnt).to_csv(R.S0 / "sens_S2_days_dropped.csv", index=False)
    s = SM.summarize(x); s.to_csv(R.S0 / "coverage_summary_sens_S2.csv", index=False, float_format="%.4f")
    c = pd.DataFrame(cnt); print("toà có ngày bị bỏ:", (c.n_days_dropped_2016 + c.n_days_dropped_2017 > 0).sum(), "tổng ngày 2016/2017:", c.n_days_dropped_2016.sum(), c.n_days_dropped_2017.sum())
    print(s[s.period_m == 12][["method", "sub", "n", "coverage", "cov_wilson_lo", "cov_wilson_hi", "false_claim", "z_sd"]].round(3).to_string())
