"""N01 P2 Việc 2.3 — kiểm năm 2011 của UCI trên nửa KHÁM PHÁ. Ghi P2/explore_uci2011.csv (+ .md viết tay từ số này)."""
import io, json, time, zipfile, numpy as np, pandas as pd
import p1_common as U

UD = U.D / "uci"


def main():
    sp = pd.read_csv(U.P1 / "UCI_SPLIT_N01.csv"); keep = sp[sp.role == "kham_pha"].client_id.tolist()
    z = zipfile.ZipFile(UD / "electricityloaddiagrams20112014.zip"); name = [n for n in z.namelist() if n.endswith(".txt") and "MACOSX" not in n][0]
    with z.open(name) as f:
        df = pd.read_csv(f, sep=";", decimal=",", index_col=0, parse_dates=True, usecols=lambda c: c == "Unnamed: 0" or c == "" or c in keep)
    assert set(df.columns) <= set(keep)
    with open(U.D / "p1_read_log.jsonl", "a", encoding="utf-8") as lf:
        lf.write(json.dumps(dict(time=time.strftime("%Y-%m-%dT%H:%M:%S"), what="p2_uci2011_usecols", n_cols=len(df.columns), roles=["kham_pha"])) + "\n")
    df.index = df.index - pd.Timedelta(minutes=15)
    daily = (df.groupby(df.index.normalize()).sum() / 4.0).loc["2011-01-01":"2014-12-31"]
    rows = []
    for c in daily.columns:
        d = daily[c]; pos = d[d > 0]
        r = dict(client_id=c, first_day_pos=str(pos.index.min().date()) if len(pos) else "", last_day_pos=str(pos.index.max().date()) if len(pos) else "")
        for y in (2011, 2012, 2013, 2014):
            dy = d.loc[str(y)]; r[f"zero_frac_{y}"] = float((dy <= 0).mean()); r[f"kwh_{y}"] = float(dy.sum())
        r["ratio_2011_2012"] = r["kwh_2011"] / r["kwh_2012"] if r["kwh_2012"] > 0 else np.nan
        r["ratio_2013_2012"] = r["kwh_2013"] / r["kwh_2012"] if r["kwh_2012"] > 0 else np.nan
        r["ratio_2014_2013"] = r["kwh_2014"] / r["kwh_2013"] if r["kwh_2013"] > 0 else np.nan
        rows.append(r)
    t = pd.DataFrame(rows)
    act = pd.read_csv(UD / "uci_activity_khampha.csv", index_col=0); t["active_all4"] = t.client_id.map(act.active_all4)
    U.write_csv(t, U.P2 / "explore_uci2011.csv", float_format="%.5f")
    # nhịp trong năm 2011 của nhóm hoạt động đủ 4 năm: tổng ngày toàn nhóm theo tháng, so với 2012
    a = daily[t[t.active_all4 == True].client_id]
    mon = a.sum(axis=1).groupby([a.index.year, a.index.month]).sum().unstack(0)
    mon.to_csv(U.P2 / "explore_uci2011_monthly_active.csv", float_format="%.1f")
    A = t[t.active_all4 == True]
    out = dict(n_khampha=len(t), n_first_day_2011_01_01=int((t.first_day_pos == "2011-01-01").sum()),
               n_start_after_2011=int((t.first_day_pos > "2011-12-31").sum()),
               n_active_all4=int(len(A)),
               active_median_ratio_2011_2012=float(A.ratio_2011_2012.median()), active_median_ratio_2013_2012=float(A.ratio_2013_2012.median()),
               active_median_ratio_2014_2013=float(A.ratio_2014_2013.median()),
               active_frac_ratio_2011_2012_lt_0_8=float((A.ratio_2011_2012 < 0.8).mean()), active_frac_ratio_2013_2012_lt_0_8=float((A.ratio_2013_2012 < 0.8).mean()),
               active_mean_zero_frac_2011=float(A.zero_frac_2011.mean()), active_mean_zero_frac_2012=float(A.zero_frac_2012.mean()),
               monthly_ratio_2011_over_2012=(mon[2011] / mon[2012]).round(3).tolist())
    json.dump(out, open(U.P2 / "explore_uci2011_summary.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    U.P2 = U.ROOT / "P2"; main()
