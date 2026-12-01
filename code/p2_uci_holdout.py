"""N01 P2 Việc 4.5 — UCI nửa GIỮ KÍN theo PREREG §1b (đọc sau khi băm prereg). Đầu ra P2/uci_holdout_yearpairs.csv"""
import json, time, zipfile, itertools, numpy as np, pandas as pd
from multiprocessing import Pool
import p1_common as U

UD = U.D / "uci"; P2 = U.ROOT / "P2"; YEARS = [2011, 2012, 2013, 2014]


def load():
    sp = pd.read_csv(U.P1 / "UCI_SPLIT_N01.csv"); keep = sp[sp.role == "giu_kin"].client_id.tolist()
    z = zipfile.ZipFile(UD / "electricityloaddiagrams20112014.zip"); name = [n for n in z.namelist() if n.endswith(".txt") and "MACOSX" not in n][0]
    with z.open(name) as f:
        df = pd.read_csv(f, sep=";", decimal=",", index_col=0, parse_dates=True, usecols=lambda c: c == "Unnamed: 0" or c == "" or c in keep)
    assert set(df.columns) <= set(keep)
    with open(U.D / "p1_read_log.jsonl", "a", encoding="utf-8") as lf:
        lf.write(json.dumps(dict(time=time.strftime("%Y-%m-%dT%H:%M:%S"), what="p2_uci_holdout_usecols", n_cols=len(df.columns), roles=["giu_kin"])) + "\n")
    df.index = df.index - pd.Timedelta(minutes=15)
    daily = (df.groupby(df.index.normalize()).sum() / 4.0).loc["2011-01-01":"2014-12-31"]
    daily = daily.where(daily > 0)
    act = pd.DataFrame({y: daily.loc[str(y)].notna().mean() for y in YEARS})
    ok = act[(act >= 0.95).all(axis=1)].index.tolist()
    act.assign(active_all4=act.index.isin(ok)).to_csv(UD / "uci_activity_giukin.csv")
    daily[ok].to_parquet(UD / "uci_daily_giukin.parquet")
    return daily[ok], len(df.columns)


def _job(a):
    i, cid, E, T = a; rows = []
    for k, (ya, yb) in enumerate(itertools.permutations(YEARS, 2)):
        rows += U.fit_direction(cid, E, T, ya, yb, i + 29000000 + k * 100000, periods=(12,))
    return rows


def main():
    d, nread = load(); T = pd.read_parquet(UD / "temp_lisboa_daily.parquet")["T"]
    jobs = [(i, c, d[c], T.reindex(d.index)) for i, c in enumerate(sorted(d.columns))]
    with Pool(8) as p: res = p.map(_job, jobs, chunksize=2)
    x = pd.DataFrame([r for rr in res for r in rr]); x.to_csv(UD / "uci_holdout_intervals.csv", index=False, float_format="%.6g")
    x = x[x.method.isin(["ASH", "NW", "BAY"])].copy(); x["c"] = (x.lower + x.upper) / 2; x["h"] = (x.upper - x.lower) / 2
    rows = []
    for (ya, yb, m), g in x.groupby(["base_year", "rep_year", "method"]):
        k = int(g.contains0.sum()); n = len(g); lo, hi = U.wilson(k, n)
        rows.append(dict(base_year=int(ya), rep_year=int(yb), contains_2011=2011 in (ya, yb), method=m, n=n, n_read=nread, coverage=k / n, wilson_lo=lo, wilson_hi=hi,
                         qhat_S1=U.conformal_q((g.c.abs() / g.h).values, 0.95), common_shift_kwh_pct=g.savings.sum() / g.E_actual.sum() * 100,
                         common_shift_median_pct=float((g.savings / g.E_actual * 100).median())))
    s = pd.DataFrame(rows); s.to_csv(P2 / "uci_holdout_yearpairs.csv", index=False, float_format="%.5f")
    for sub, g0 in (("all12", s), ("no2011", s[~s.contains_2011])):
        for m, g in g0.groupby("method"):
            print(sub, m, "n", int(g.n.iloc[0]), "coverage", round(g.coverage.min(), 3), round(g.coverage.max(), 3), "| q̂", round(g.qhat_S1.min(), 2), round(g.qhat_S1.max(), 2),
                  "| shift kWh", round(g.common_shift_kwh_pct.min(), 2), round(g.common_shift_kwh_pct.max(), 2))


if __name__ == "__main__":
    main()
