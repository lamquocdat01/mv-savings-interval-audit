"""N01 S0 — B2 chuẩn bị dữ liệu (theo PREREG_S0_N01.md §2–3).
Đầu ra: _data/N01/elec_hourly.parquet (cache), daily_main.parquet, daily_ext.parquet, weather_daily.parquet,
         s0/buildings_s0.csv, s0/buildings_ext.csv, s0/weather_missing_by_site.csv, s0/filter_counts.csv
"""
import numpy as np, pandas as pd, pathlib, json
SEED = 20261130
BDG = pathlib.Path(r"D:/NEW60/_data/verify/bdg2")
D = pathlib.Path(r"D:/NEW60/_data/N01")
S0 = pathlib.Path(r"D:/NEW60/02 Working/N01_MV-savings-coverage-audit/s0")
FLAT_H = 168      # đoạn phẳng > 168 h liên tiếp → loại
GAP_INTERP_H = 2

def load_elec():
    p = D / "elec_hourly.parquet"
    if p.exists():
        return pd.read_parquet(p)
    e = pd.read_csv(BDG / "electricity_cleaned.csv", parse_dates=["timestamp"]).set_index("timestamp")
    e = e.astype("float32"); e.to_parquet(p); return e

def max_flat_run(x):
    """Độ dài (giờ) đoạn dài nhất cùng giá trị (bỏ NaN: NaN cắt đoạn)."""
    v = x.values; best = cur = 1 if len(v) else 0
    for i in range(1, len(v)):
        if not np.isnan(v[i]) and v[i] == v[i - 1]:
            cur += 1; best = max(best, cur)
        else:
            cur = 1
    return best

def max_flat_run_fast(v):
    v = np.asarray(v, float)
    same = (v[1:] == v[:-1])  # NaN != NaN → False
    if not same.any():
        return 1
    # độ dài chuỗi True dài nhất + 1
    d = np.diff(np.concatenate(([0], same.astype(int), [0])))
    starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
    return int((ends - starts).max() + 1)

def interp_short(s, maxgap):
    """Nội suy tuyến tính chỉ các gap NaN có độ dài ≤ maxgap."""
    isna = s.isna()
    if not isna.any():
        return s
    grp = (isna != isna.shift()).cumsum()
    runlen = isna.groupby(grp).transform("sum")
    filled = s.interpolate(method="linear", limit_area="inside")
    return s.where(~(isna & (runlen <= maxgap)), filled)

def daily_energy(s):
    s = interp_short(s, GAP_INTERP_H)
    g = s.groupby(s.index.normalize())
    out = g.sum(min_count=24)
    out[g.count() < 24] = np.nan
    return out

def weather_daily():
    w = pd.read_csv(D / "weather.csv", parse_dates=["timestamp"])
    rows, outs = [], {}
    full = pd.date_range("2016-01-01", "2017-12-31 23:00", freq="h")
    for site, g in w.groupby("site_id"):
        t = g.drop_duplicates("timestamp").set_index("timestamp")["airTemperature"].reindex(full)
        miss_h = t.isna().mean()
        t2 = interp_short(t, 6)
        gd = t2.groupby(t2.index.normalize())
        dm = gd.mean(); cnt = gd.count()
        dm[cnt < 12] = np.nan
        nd_raw = dm.isna().sum()
        dm2 = interp_short(dm, 3)
        rows.append(dict(site_id=site, hourly_missing_frac=round(miss_h, 5), days_lt12h=int(nd_raw),
                         days_filled_interp=int(nd_raw - dm2.isna().sum()), days_still_missing=int(dm2.isna().sum())))
        outs[site] = dm2
    wd = pd.DataFrame(outs)
    wd.to_parquet(D / "weather_daily.parquet")
    pd.DataFrame(rows).to_csv(S0 / "weather_missing_by_site.csv", index=False)
    return wd

def stratified_sample(df, n, rng):
    counts = df.site_id.value_counts().sort_index()
    quota = counts / counts.sum() * n
    base = np.floor(quota).astype(int); rem = n - base.sum()
    order = (quota - base).sort_values(ascending=False).index[:rem]
    base[order] += 1
    pick = []
    for site, k in base.items():
        ids = sorted(df.loc[df.site_id == site, "building_id"])
        pick += list(rng.choice(ids, size=k, replace=False))
    return sorted(pick)

def main():
    e = load_elec()
    meta = pd.read_csv(BDG / "metadata.csv").set_index("building_id")
    lr = pd.read_csv(BDG / "longest_run.csv", index_col=0).iloc[:, 0]
    mf = pd.read_csv(BDG / "missing.csv", index_col=0).iloc[:, 0]
    wd = weather_daily()
    counts = []
    # ---- tập chính ----
    cand = lr[lr >= 17472].index.tolist()
    counts.append(("main", "1_longest_run>=17472h", len(cand)))
    flat = {b: max_flat_run_fast(e[b].values) for b in cand}
    keep = [b for b in cand if flat[b] <= FLAT_H]
    counts.append(("main", "2_no_flat_run>168h", len(keep)))
    df = pd.DataFrame({"building_id": keep, "site_id": [meta.loc[b, "site_id"] for b in keep]})
    rng = np.random.default_rng(SEED)
    if len(df) > 100:
        sel = stratified_sample(df, 100, rng); note = "stratified_100"
    else:
        sel = sorted(keep); note = f"all_{len(keep)}_(<=100)"
    counts.append(("main", f"3_selected_{note}", len(sel)))
    rows = []
    for b in cand:
        rows.append(dict(building_id=b, site_id=meta.loc[b, "site_id"], primaryspaceusage=meta.loc[b, "primaryspaceusage"],
                         sqm=meta.loc[b, "sqm"], missing_frac=round(float(mf.get(b, np.nan)), 6), longest_run_h=int(lr[b]),
                         max_flat_run_h=flat[b], selected=b in sel,
                         exclusion_reason="" if b in sel else ("flat_run>168h" if flat[b] > FLAT_H else "not_sampled")))
    pd.DataFrame(rows).to_csv(S0 / "buildings_s0.csv", index=False)
    daily = pd.DataFrame({b: daily_energy(e[b]) for b in sel})
    daily.to_parquet(D / "daily_main.parquet")
    # ---- tập mở rộng (thiếu ≤ 1 %), dùng cho vùng xám / phân tích phụ ----
    ext = mf[mf <= 0.01].index.tolist()
    counts.append(("ext", "1_missing<=1%", len(ext)))
    flat_e = {b: max_flat_run_fast(e[b].values) for b in ext}
    ext2 = [b for b in ext if flat_e[b] <= FLAT_H]
    counts.append(("ext", "2_no_flat_run>168h", len(ext2)))
    de = pd.DataFrame({b: daily_energy(e[b]) for b in ext2})
    base_ok = de.loc["2016"].notna().sum() >= 300
    rep_ok = pd.Series(True, index=de.columns)
    for end in ["2017-03-31", "2017-06-30", "2017-12-31"]:
        blk = de.loc["2017-01-01":end]
        rep_ok &= blk.notna().mean() >= 0.90
    wsites = set(wd.columns)
    site_ok = pd.Series([meta.loc[b, "site_id"] in wsites for b in de.columns], index=de.columns)
    ext3 = [b for b in de.columns if base_ok[b] and rep_ok[b] and site_ok[b]]
    counts.append(("ext", "3_valid_days(base>=300,rep>=90%)", len(ext3)))
    de[ext3].to_parquet(D / "daily_ext.parquet")
    rows = []
    for b in ext:
        reason = "" if b in ext3 else ("flat_run>168h" if flat_e[b] > FLAT_H else
                 ("baseline<300d" if not base_ok.get(b, False) else ("report<90%" if not rep_ok.get(b, False) else "no_weather")))
        rows.append(dict(building_id=b, site_id=meta.loc[b, "site_id"], primaryspaceusage=meta.loc[b, "primaryspaceusage"],
                         sqm=meta.loc[b, "sqm"], missing_frac=round(float(mf[b]), 6), max_flat_run_h=flat_e[b],
                         in_main=b in sel, selected=b in ext3, exclusion_reason=reason))
    pd.DataFrame(rows).to_csv(S0 / "buildings_ext.csv", index=False)
    pd.DataFrame(counts, columns=["set", "step", "n_buildings"]).to_csv(S0 / "filter_counts.csv", index=False)
    print(pd.DataFrame(counts))

if __name__ == "__main__":
    main()
