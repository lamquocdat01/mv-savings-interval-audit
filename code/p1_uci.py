"""N01 P1 Việc 6 — UCI ElectricityLoadDiagrams20112014, nửa khám phá. KHÁM PHÁ. DESIGN §5.
python p1_uci.py split  → P1/UCI_SPLIT_N01.csv + .sha256 (chỉ đọc dòng tiêu đề)
python p1_uci.py prep   → _data/N01/uci/uci_daily_khampha.parquet, _data/N01/uci/temp_lisboa_daily.parquet (+ log cột đã đọc)
python p1_uci.py fit    → _data/N01/uci/uci_intervals.csv (cache)
python p1_uci.py summ   → P1/uci_yearpairs.csv
"""
import sys, io, json, time, zipfile, hashlib, datetime, itertools, numpy as np, pandas as pd
from multiprocessing import Pool
import p1_common as U

UD = U.D / "uci"; ZIP = UD / "electricityloaddiagrams20112014.zip"; YEARS = [2011, 2012, 2013, 2014]


def _open():
    z = zipfile.ZipFile(ZIP); name = [n for n in z.namelist() if n.lower().endswith(".txt")][0]
    return z, name


def split():
    z, name = _open()
    with z.open(name) as f:
        hdr = io.TextIOWrapper(f, encoding="utf-8").readline().strip().split(";")
    ids = [h.strip('"') for h in hdr[1:]]
    rows = [dict(client_id=i, sha256=hashlib.sha256(i.encode()).hexdigest(), role="kham_pha" if int(hashlib.sha256(i.encode()).hexdigest(), 16) % 2 == 0 else "giu_kin") for i in ids]
    d = pd.DataFrame(rows); d.to_csv(U.P1 / "UCI_SPLIT_N01.csv", index=False)
    h = hashlib.sha256((U.P1 / "UCI_SPLIT_N01.csv").read_bytes()).hexdigest()
    (U.P1 / "UCI_SPLIT_N01.sha256").write_text(f"{h}  UCI_SPLIT_N01.csv\n{datetime.datetime.now().astimezone().isoformat(timespec='seconds')}\n", encoding="utf-8")
    print(d.role.value_counts().to_dict(), h)


def prep():
    sp = pd.read_csv(U.P1 / "UCI_SPLIT_N01.csv"); keep = sp[sp.role == "kham_pha"].client_id.tolist()
    z, name = _open()
    with z.open(name) as f:
        df = pd.read_csv(f, sep=";", decimal=",", index_col=0, parse_dates=True, usecols=lambda c: c == "Unnamed: 0" or c == "" or c in keep)
    assert set(df.columns) <= set(keep), "đọc nhầm cột giữ kín"
    with open(U.D / "p1_read_log.jsonl", "a", encoding="utf-8") as lf:
        lf.write(json.dumps(dict(time=time.strftime("%H:%M:%S"), what="uci_usecols", n_cols=len(df.columns), roles=sorted(sp.set_index("client_id").loc[df.columns, "role"].unique()))) + "\n")
    # nhãn thời điểm là cuối khoảng 15 phút → lùi 15 phút để gán đúng ngày
    df.index = df.index - pd.Timedelta(minutes=15)
    daily = (df.groupby(df.index.normalize()).sum() / 4.0).loc["2011-01-01":"2014-12-31"]
    daily = daily.where(daily > 0)
    act = pd.DataFrame({y: daily.loc[str(y)].notna().mean() for y in YEARS})
    ok = act[(act >= 0.95).all(axis=1)].index.tolist()
    act.assign(active_all4=act.index.isin(ok)).to_csv(UD / "uci_activity_khampha.csv")
    daily[ok].to_parquet(UD / "uci_daily_khampha.parquet")
    t = pd.read_csv(UD / "ghcnd_PO000008535_2011_2014.csv", parse_dates=["DATE"]).set_index("DATE")
    tav = t.TAVG.fillna((t.TMAX + t.TMIN) / 2)
    tav = tav.reindex(pd.date_range("2011-01-01", "2014-12-31")).interpolate(limit=3)
    tav.to_frame("T").to_parquet(UD / "temp_lisboa_daily.parquet")
    print("kham_pha đọc:", len(df.columns), "| hoạt động đủ 4 năm:", len(ok), "| nhiệt độ thiếu sau nội suy:", int(tav.isna().sum()))


def _job(a):
    i, cid, E, T = a; rows = []
    for k, (ya, yb) in enumerate(itertools.permutations(YEARS, 2)):
        try:
            r = U.fit_direction(cid, E, T, ya, yb, i + 13000000 + k * 100000, periods=(12,))
        except Exception as e:
            r = [dict(building_id=cid, base_year=ya, rep_year=yb, error=repr(e)[:100])]
        rows += r
    return rows


def fit():
    d = pd.read_parquet(UD / "uci_daily_khampha.parquet"); T = pd.read_parquet(UD / "temp_lisboa_daily.parquet")["T"]
    sp = pd.read_csv(U.P1 / "UCI_SPLIT_N01.csv").set_index("client_id")
    assert (sp.loc[d.columns, "role"] == "kham_pha").all()
    jobs = [(i, c, d[c], T.reindex(d.index)) for i, c in enumerate(sorted(d.columns))]
    with Pool(8) as p: res = p.map(_job, jobs, chunksize=2)
    out = pd.DataFrame([r for rr in res for r in rr]); out["site_id"] = "UCI_PT"
    out.to_csv(UD / "uci_intervals.csv", index=False, float_format="%.6g"); print(out.shape)


def summ():
    x = pd.read_csv(UD / "uci_intervals.csv"); x = x[x.method.isin(["ASH", "NW", "BAY", "OLS_ref"])]
    x["c"] = (x.lower + x.upper) / 2; x["h"] = (x.upper - x.lower) / 2
    rows = []
    for (ya, yb, m), g in x.groupby(["base_year", "rep_year", "method"]):
        k = int(g.contains0.sum()); n = len(g); lo, hi = U.wilson(k, n)
        rows.append(dict(base_year=int(ya), rep_year=int(yb), gap_years=int(yb - ya), method=m, n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi,
                         false_claim=g.claim.mean(), miss_upper_lt0=(g.upper < 0).mean(), qhat_S1=U.conformal_q((g.c.abs() / g.h).values, 0.95),
                         common_shift_pct=g.savings.sum() / g.E_actual.sum() * 100, placebo_savings_pct_median=(g.savings / g.E_actual * 100).median(),
                         width_median_pct=g.width_pct.median()))
    s = pd.DataFrame(rows); U.write_csv(s, U.P1 / "uci_yearpairs.csv", float_format="%.4f")
    print(s[s.method != "OLS_ref"].pivot_table(index=["base_year", "rep_year"], columns="method", values=["coverage", "qhat_S1"]).round(3).to_string())
    print(s[s.method == "ASH"][["base_year", "rep_year", "common_shift_pct"]].round(2).to_string())
    for m, g in s.groupby("method"): print(m, "q̂ min–max", round(g.qhat_S1.min(), 2), round(g.qhat_S1.max(), 2), "| shift min–max", round(g.common_shift_pct.min(), 2), round(g.common_shift_pct.max(), 2))


if __name__ == "__main__":
    {"split": split, "prep": prep, "fit": fit, "summ": summ}[sys.argv[1]]()
