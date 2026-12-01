"""N01 D0 — kiểm điều kiện ứng viên. CHỈ đếm: số công tơ, khoảng thời gian, tỉ lệ giờ thiếu theo công tơ × năm, số công tơ qua luật L2 (PREREG)
theo từng cặp năm liền kề, số site. KHÔNG fit, KHÔNG vẽ, KHÔNG so mức tiêu thụ giữa các năm.
python d0_scan.py eweld | goiener   → D0/scan_<tên>_*.csv"""
import sys, io, zipfile, pathlib, numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import p1_common as U  # chỉ dùng hàm luật L2 (flat_run_mask, interp_short, daily_energy)

C = pathlib.Path(r"D:/NEW60/_data/N01/N01_candidates"); OUT = U.ROOT / "D0"
NONRES_EXCL = {"A", "B", "C", "D", "E", "F"}  # nông nghiệp, khai khoáng, sản xuất, điện–nước, xây dựng → không coi là "toà" thương mại/dịch vụ


def l2_year_ok(d, yr):
    """Luật L2 (PREREG): năm có ≥ 90 % ngày hợp lệ và mỗi tháng ≥ 20 ngày hợp lệ."""
    dy = d.loc[f"{yr}-01-01":f"{yr}-12-31"]
    full = pd.date_range(f"{yr}-01-01", f"{yr}-12-31", freq="D"); dy = dy.reindex(full)
    return bool(dy.notna().mean() >= 0.90 and (dy.notna().groupby(dy.index.month).sum() >= 20).all())


def hourly_from_15min(s):
    s = s[~s.index.duplicated()].sort_index()
    g = s.resample("h"); h = g.sum(min_count=4); h[g.count() < 4] = np.nan
    return h


def eweld():
    z = zipfile.ZipFile(C / "eweld" / "EWELD.zip")
    city = {}
    for k in (1, 2, 3):
        for u in pd.read_csv(io.BytesIO(z.read(f"EWELD/User Location/U_CT{k}.csv")))["User No."]: city[u] = f"CT{k}"
    rows, l2 = [], []
    years = range(2016, 2023)
    for n in z.namelist():
        if not (n.startswith("EWELD/Electricity Consumption/") and n.endswith(".csv")): continue
        parts = n.split("/"); sec, div, uid = parts[2], parts[3][:3], parts[-1][:-4]
        x = pd.read_csv(io.BytesIO(z.read(n)), parse_dates=["Time"]).set_index("Time")["Value"].astype(float)
        ndup = int(x.index.duplicated().sum())
        h = hourly_from_15min(x).reindex(pd.date_range(f"{x.index.min():%Y-%m-%d}", f"{x.index.max():%Y-%m-%d} 23:00", freq="h"))
        r = dict(user=uid, section=sec, division=div, city=city.get(uid, "?"), commercial=sec not in NONRES_EXCL, start=x.index.min(), end=x.index.max(),
                 n_15min=len(x), dup_15min=ndup)
        for y in years:
            hy = h.loc[f"{y}-01-01":f"{y}-12-31 23:00"].reindex(pd.date_range(f"{y}-01-01", f"{y}-12-31 23:00", freq="h"))
            r[f"miss_{y}"] = float(hy.isna().mean())
        rows.append(r)
        v = h.copy(); v = v.mask(U.flat_run_mask(v.values, 24) | (v.values == 0) | (v.values < 0)); v = U.interp_short(v, 2); d = U.daily_energy(v)
        ok = {y: l2_year_ok(d, y) for y in years}
        l2.append(dict(user=uid, section=sec, city=r["city"], commercial=r["commercial"], **{f"L2_{y}": ok[y] for y in years}))
    a = pd.DataFrame(rows); b = pd.DataFrame(l2)
    a.to_csv(OUT / "scan_eweld_meters.csv", index=False); b.to_csv(OUT / "scan_eweld_l2.csv", index=False)
    summ = []
    for grp, g in (("all", b), ("commercial", b[b.commercial])):
        for y in range(2016, 2022):
            both = g[f"L2_{y}"] & g[f"L2_{y + 1}"]
            summ.append(dict(group=grp, pair=f"{y}-{y + 1}", n_meters=len(g), n_L2_both=int(both.sum()),
                             by_city="; ".join(f"{c}:{int(both[g.city == c].sum())}" for c in sorted(g.city.unique()))))
        three = g["L2_2017"] & g["L2_2018"] & g["L2_2019"]
        summ.append(dict(group=grp, pair="2017-2018-2019 (3 năm)", n_meters=len(g), n_L2_both=int(three.sum()),
                         by_city="; ".join(f"{c}:{int(three[g.city == c].sum())}" for c in sorted(g.city.unique()))))
    s = pd.DataFrame(summ); s.to_csv(OUT / "scan_eweld_l2_pairs.csv", index=False)
    print(a.groupby(["city", "commercial"]).size().to_string()); print(s.to_string(index=False))
    print("missing hourly, median by year:", {y: round(a[f"miss_{y}"].median(), 3) for y in years})


def goiener():
    m = pd.read_csv(C / "goiener" / "metadata_v1.csv")
    m["start"] = pd.to_datetime(m.start_date, errors="coerce", utc=True).dt.tz_localize(None); m["end"] = pd.to_datetime(m.end_date, errors="coerce", utc=True).dt.tz_localize(None)
    tar = m.contracted_tariff.astype(str).str[:1]
    m["tariff_group"] = np.where(tar.isin(["3", "6"]), "3.X/6.X (SME lớn, công nghiệp, thương mại lớn)", "2.X (hộ, SME nhỏ)")
    def full_years(r):
        if pd.isna(r.start) or pd.isna(r.end): return []
        return [y for y in range(2014, 2023) if r.start <= pd.Timestamp(f"{y}-01-01") and r.end >= pd.Timestamp(f"{y}-12-31")]
    m["full_years"] = m.apply(full_years, axis=1)
    for y in range(2018, 2022): m[f"pair_{y}_{y + 1}"] = m.full_years.apply(lambda fy, y=y: y in fy and (y + 1) in fy)
    m["ge3_incl2019"] = m.full_years.apply(lambda fy: len(fy) >= 3 and any(x >= 2019 for x in fy))
    rows = []
    for grp, g in m.groupby("tariff_group"):
        r = dict(group=grp, n=len(g), provinces=g.province.nunique(), municipalities=g.municipality.nunique(),
                 missing_pct_median=g.missing_samples_pct.median(), ge3_incl2019=int(g.ge3_incl2019.sum()))
        for y in range(2018, 2022): r[f"pair_{y}_{y + 1}"] = int(g[f"pair_{y}_{y + 1}"].sum())
        r["pair_2018_2019_municipalities"] = g[g.pair_2018_2019].municipality.nunique()
        rows.append(r)
    cn = pd.to_numeric(m.cnae.astype(str).str[:2], errors="coerce")
    m["cnae_group"] = np.where(cn == 98, "CNAE 98 (hộ gia đình)", np.where(cn.isna(), "CNAE trống", "CNAE khác 98 (phi dân cư)"))
    for grp, g in m.groupby("cnae_group"):
        r = dict(group=grp, n=len(g), provinces=g.province.nunique(), municipalities=g.municipality.nunique(),
                 missing_pct_median=g.missing_samples_pct.median(), ge3_incl2019=int(g.ge3_incl2019.sum()))
        for y in range(2018, 2022): r[f"pair_{y}_{y + 1}"] = int(g[f"pair_{y}_{y + 1}"].sum())
        r["pair_2018_2019_municipalities"] = g[g.pair_2018_2019].municipality.nunique()
        r["pair_2018_2019_provinces"] = g[g.pair_2018_2019].province.nunique()
        rows.append(r)
    s = pd.DataFrame(rows); s.to_csv(OUT / "scan_goiener_metadata.csv", index=False); print(s.T.to_string())
    print("cột metadata:", list(m.columns)[:30])
    p = pd.read_csv(C / "goiener" / "metadata_public_v7.1.csv"); print("v7.1 metadata_public:", p.shape, list(p.columns))
    print(p.iloc[:, 1].value_counts().head(10).to_string())


if __name__ == "__main__":
    dict(eweld=eweld, goiener=goiener)[sys.argv[1]]()
