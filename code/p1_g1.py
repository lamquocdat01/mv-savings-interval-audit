"""N01 P1 Việc 2 — G1: {cleaned, raw} × {L1, L2} × 2 chiều. KHÁM PHÁ, 9 site kham_pha.
python p1_g1.py prep   → _data/N01/p1_daily_{ver}_{rule}.parquet + P1/g1_filter_counts.csv
python p1_g1.py fit    → _data/N01/p1_intervals_{ver}_{rule}.csv (cache)
python p1_g1.py summ   → P1/g1_coverage.csv
"""
import sys, json, time, numpy as np, pandas as pd
from multiprocessing import Pool
import p1_common as U

COMBOS = [("cleaned", "L1"), ("cleaned", "L2"), ("raw", "L1"), ("raw", "L2")]
LOG = U.D / "p1_read_log.jsonl"


def log_read(what, cols):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(dict(time=time.strftime("%H:%M:%S"), what=what, n_cols=len(cols), sites=sorted({U.site_of(c) for c in cols})), ensure_ascii=False) + "\n")


def candidates():
    mf = pd.read_csv(U.BDG / "missing.csv", index_col=0).iloc[:, 0]
    ids = [b for b in mf.index if U.site_of(b) in U.KHAM_PHA and mf[b] <= 0.05]
    return sorted(ids), mf


def load_hourly(ver, ids):
    U.assert_kham_pha(ids)
    if ver == "cleaned":
        h = pd.read_parquet(U.D / "elec_hourly.parquet", columns=ids)
    else:
        cache = U.D / "bdg2_raw" / "raw_khampha.parquet"
        if cache.exists():
            h = pd.read_parquet(cache)  # cache chỉ chứa cột của 9 site khám phá
        else:
            hdr = pd.read_csv(U.D / "bdg2_raw" / "electricity_raw.csv", nrows=0).columns
            use = ["timestamp"] + [c for c in hdr if c != "timestamp" and U.site_of(c) in U.KHAM_PHA]
            U.assert_kham_pha(use[1:])
            h = pd.read_csv(U.D / "bdg2_raw" / "electricity_raw.csv", usecols=use, parse_dates=["timestamp"]).set_index("timestamp")
            h = h.groupby(level=0).mean()  # trùng timestamp (nếu có) → trung bình, ghi số trùng
            h = h.reindex(pd.date_range("2016-01-01", "2017-12-31 23:00", freq="h")).astype("float32")
            h.to_parquet(cache)
            log_read("raw_csv_usecols", use[1:])
        h = h[[c for c in ids if c in h.columns]]
    log_read(f"hourly_{ver}", list(h.columns))
    return h


def windows_ok(d, year):
    ok = d.loc[f"{year}-01-01":f"{year}-12-31"].notna().sum() >= 300
    for per in (3, 6, 12):
        end = (pd.Timestamp(f"{year}-01-01") + pd.DateOffset(months=per) - pd.Timedelta(days=1))
        ok &= d.loc[f"{year}-01-01":end].notna().mean() >= 0.90
    return ok


def prep():
    ids, mf = candidates(); rows = []
    for ver in ("cleaned", "raw"):
        h = load_hourly(ver, ids)
        for rule in ("L1", "L2"):
            cnt = pd.DataFrame({"building_id": ids}); cnt["site_id"] = cnt.building_id.map(U.site_of)
            cnt["in_file"] = cnt.building_id.isin(h.columns)
            daily, keep = {}, {}
            for b in ids:
                if b not in h.columns: keep[b] = "not_in_file"; continue
                v = h[b].astype(float)
                if rule == "L1":
                    if U.max_flat_run(v.values) > 168: keep[b] = "flat>168h"; continue
                    d = U.daily_energy(v)
                    if not (windows_ok(d, 2016) and windows_ok(d, 2017)): keep[b] = "valid_days"; continue
                else:
                    m = U.flat_run_mask(v.values, 24) | (v.values == 0) | (v.values < 0)
                    v = v.mask(m); d = U.daily_energy(v)
                    ok = True
                    for yr in (2016, 2017):
                        dy = d.loc[f"{yr}-01-01":f"{yr}-12-31"]
                        ok &= dy.notna().mean() >= 0.90 and (dy.notna().groupby(dy.index.month).sum() >= 20).all()
                    if not ok: keep[b] = "valid_days"; continue
                keep[b] = "kept"; daily[b] = d
            pd.DataFrame(daily).to_parquet(U.D / f"p1_daily_{ver}_{rule}.parquet")
            cnt["status"] = cnt.building_id.map(keep)
            for site, g in cnt.groupby("site_id"):
                rows.append(dict(version=ver, rule=rule, site_id=site, n_missing_le5pct=len(g), n_in_file=int(g.in_file.sum()),
                                 n_excl_flat168=int((g.status == "flat>168h").sum()), n_excl_valid_days=int((g.status == "valid_days").sum()),
                                 n_kept=int((g.status == "kept").sum())))
            print(ver, rule, "kept", sum(1 for v in keep.values() if v == "kept"))
    c = pd.DataFrame(rows)
    tot = c.groupby(["version", "rule"], as_index=False)[[x for x in c.columns if x.startswith("n_")]].sum(); tot["site_id"] = "ALL"
    U.write_csv(pd.concat([c, tot], ignore_index=True), U.P1 / "g1_filter_counts.csv")


def _job(a):
    idx, b, E, T, ver, rule = a
    off = idx + (7000000 if ver == "raw" else 0) + (11000000 if rule == "L2" else 0)
    rows = U.fit_direction(b, E, T, 2016, 2017, off) + U.fit_direction(b, E, T, 2017, 2016, off + 500000)
    for r in rows: r.update(version=ver, rule=rule, direction="forward" if r["base_year"] == 2016 else "reverse")
    return rows


def fit():
    wd = pd.read_parquet(U.D / "weather_daily.parquet")
    for ver, rule in COMBOS:
        d = pd.read_parquet(U.D / f"p1_daily_{ver}_{rule}.parquet"); U.assert_kham_pha(d.columns)
        jobs = [(i, b, d[b], wd[U.site_of(b)].reindex(d.index), ver, rule) for i, b in enumerate(sorted(d.columns))]
        with Pool(8) as pool: res = pool.map(_job, jobs, chunksize=4)
        out = pd.DataFrame([r for rr in res for r in rr])
        out.to_csv(U.D / f"p1_intervals_{ver}_{rule}.csv", index=False, float_format="%.6g")
        print(ver, rule, out.building_id.nunique(), "toà", len(out), "dòng")


def summ():
    rows = []
    for ver, rule in COMBOS:
        x = pd.read_csv(U.D / f"p1_intervals_{ver}_{rule}.csv")
        for (dr, per, m), g in x.groupby(["direction", "period_m", "method"]):
            k = int(g.contains0.sum()); n = len(g); lo, hi = U.wilson(k, n); fl, fh = U.wilson(int(g.claim.sum()), n)
            rows.append(dict(version=ver, rule=rule, direction=dr, period_m=per, method=m, n=n, coverage=k / n, cov_wilson_lo=lo, cov_wilson_hi=hi,
                             false_claim=g.claim.mean(), fc_wilson_lo=fl, fc_wilson_hi=fh, miss_upper_lt0=(g.upper < 0).mean(),
                             width_median_pct=g.width_pct.median(), placebo_savings_pct_median=(g.savings / g.E_actual * 100).median()))
    s = pd.DataFrame(rows); U.write_csv(s, U.P1 / "g1_coverage.csv", float_format="%.4f")
    t = s[(s.period_m == 12) & s.method.isin(["ASH", "NW", "BAY"])]
    print(t.pivot_table(index=["version", "rule"], columns=["direction", "method"], values="coverage").round(3).to_string())
    print("G1 PASS:", bool((t.coverage < 0.70).all()), "| max coverage 12 th:", round(t.coverage.max(), 3))


if __name__ == "__main__":
    {"prep": prep, "fit": fit, "summ": summ}[sys.argv[1]]()
