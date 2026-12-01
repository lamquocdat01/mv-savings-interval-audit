"""N01 P6 Việc 1.3 — từ GoiEner v1 raw.tzst: chuỗi giờ → luật L2 (PREREG_N01, như p1_g1 rule L2) → năng lượng ngày.
Giờ: nhãn gốc là giờ địa phương, cuối khoảng → lùi 1 h; giờ thiếu ngày đổi giờ mùa xuân được lấp bởi nội suy ≤ 2 h của L2.
Trùng timestamp: lấy trung bình (đếm số trùng). Chỉ đếm và lưu chuỗi ngày; KHÔNG fit.
Ghi: _data/N01/goiener/daily_L2_{kham_pha,giu_kin}.parquet (float32), R1/goiener_l2_by_year.csv (theo điểm × năm), R1/goiener_counts.csv."""
import io, tarfile, pathlib, numpy as np, pandas as pd, zstandard
from multiprocessing import Pool
import p1_common as U

RAW = pathlib.Path(r"D:/NEW60/_data/N01/N01_candidates/goiener/raw.tzst"); OUTD = pathlib.Path(r"D:/NEW60/_data/N01/goiener")
R1 = U.ROOT / "R1"; YEARS = list(range(2014, 2023))
GRID = pd.date_range("2014-01-01", "2022-12-31 23:00", freq="h")


def l2_year_ok(d, yr):
    dy = d.loc[f"{yr}-01-01":f"{yr}-12-31"].reindex(pd.date_range(f"{yr}-01-01", f"{yr}-12-31", freq="D"))
    return bool(dy.notna().mean() >= 0.90 and (dy.notna().groupby(dy.index.month).sum() >= 20).all())


def proc(a):
    user, b = a
    x = pd.read_csv(io.BytesIO(b), header=None, names=["ts", "kwh"], parse_dates=["ts"])
    x["ts"] = x.ts - pd.Timedelta(hours=1)
    ndup = int(x.ts.duplicated().sum()); s = x.groupby("ts").kwh.mean().reindex(GRID).astype(float)
    row = dict(user=user, n_dup=ndup)
    for y in YEARS: row[f"miss_{y}"] = float(s.loc[f"{y}"].isna().mean())
    v = s.mask(U.flat_run_mask(s.values, 24) | (s.values == 0) | (s.values < 0)); v = U.interp_short(v, 2); d = U.daily_energy(v)
    for y in YEARS: row[f"L2_{y}"] = l2_year_ok(d, y)
    return row, d.astype("float32")


def members(keep):
    with open(RAW, "rb") as f:
        t = tarfile.open(fileobj=zstandard.ZstdDecompressor().stream_reader(f), mode="r|")
        for m in t:
            if not m.isfile(): continue
            u = pathlib.Path(m.name).stem
            if u in keep: yield u, t.extractfile(m).read()


if __name__ == "__main__":
    sp = pd.read_csv(R1 / "GOIENER_SPLIT.csv"); sp = sp[sp.role != "excluded_no_province"]; role = sp.set_index("user").role.to_dict()
    OUTD.mkdir(parents=True, exist_ok=True); rows = []; daily = {"kham_pha": {}, "giu_kin": {}}
    with Pool(8) as p:
        for row, d in p.imap_unordered(proc, members(set(role)), chunksize=8):
            rows.append(row); daily[role[row["user"]]][row["user"]] = d
            if len(rows) % 2000 == 0: print(len(rows), flush=True)
    for r, dd in daily.items(): pd.DataFrame(dd).to_parquet(OUTD / f"daily_L2_{r}.parquet")
    t = pd.DataFrame(rows).merge(sp, on="user"); t.to_csv(R1 / "goiener_l2_by_year.csv", index=False)
    print("điểm đã xử lý:", len(t), "| trong metadata (có tỉnh):", len(sp))
