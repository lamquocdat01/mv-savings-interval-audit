"""N01 P6 Việc 4 — phân tích giữ kín GoiEner theo prereg/PREREG2_N01.md. CHỈ chạy sau khi tag `prereg2` đã ở trên GitHub
và SHA-256 của PREREG2_N01.md khớp file băm (cổng kiểm ở gate()).
python p6_heldout.py fit   → _data/N01/goiener/heldout_intervals.csv.gz
python p6_heldout.py analyze → R1/heldout/*.csv, R1/h_tests_repl.csv, R1/numbers_repl.json"""
import sys, json, time, hashlib, subprocess, numpy as np, pandas as pd
from multiprocessing import Pool
import p1_common as U
import p6_common as G

OUT = G.R1 / "heldout"; CACHE = G.GD / "heldout_intervals.csv.gz"
REPO = "https://github.com/lamquocdat01/mv-savings-interval-audit.git"
PRE = U.ROOT / "repo" / "prereg"


def gate():
    h = hashlib.sha256((PRE / "PREREG2_N01.md").read_bytes()).hexdigest()
    rec = (PRE / "PREREG2_N01.sha256").read_text(encoding="utf-8").split()[0]
    assert h == rec, "PREREG2 đã bị sửa sau khi băm"
    tags = subprocess.run(["git", "ls-remote", "--tags", REPO, "prereg2"], capture_output=True, text=True).stdout
    assert "refs/tags/prereg2" in tags, "tag prereg2 chưa có trên GitHub → không được mở chuỗi giữ kín"
    print("cổng PREREG2 OK:", h[:12], tags.split()[0][:12])


def _job(a):
    user, pop, prov, selfg, E, T, tasks = a; rows = []
    for task in tasks:
        kind = task[0]
        try:
            if kind == "pair":
                _, y0, y1, dirs, tag = task
                for by, ry, dr in ((y0, y1, "forward"), (y1, y0, "reverse")):
                    if dr not in dirs: continue
                    r = U.fit_direction(user, E, T, by, ry, G.seed_of(user) + (0 if dr == "forward" else 500000), periods=(12,), use_bay=(pop == "NR" or G.bay_sub(user)))
                    for x in r: x.update(task=tag, pair=f"{y0}-{y1}", direction=dr)
                    rows += r
            else:  # multi-year baseline → 2019
                for nb, b0 in ((1, "2018-01-01"), (2, "2017-01-01"), (3, "2016-01-01")):
                    r = G.fit_range(user, E, T, b0, "2018-12-31", "2019-01-01", use_bay=(pop == "NR" or G.bay_sub(user)), seed_off=G.seed_of(user) + 700000 + nb)
                    for x in r: x.update(task=f"R-M_{nb}y", pair="base→2019", direction="forward")
                    rows += r
        except Exception as e:
            rows.append(dict(building_id=user, task=str(task[:2]), error=str(e)[:80]))
    for x in rows: x.update(population=pop, province=prov, self_gen=selfg)
    return rows


def fit():
    gate(); OUT.mkdir(parents=True, exist_ok=True); t0 = time.time()
    t = G.table(); t = t[t.role == "giu_kin"].reset_index(drop=True)
    d = pd.read_parquet(G.GD / "daily_L2_giu_kin.parquet"); temp = pd.read_parquet(G.TEMP)
    el = {"main": G.eligible(t, [2018, 2019]), "t1617": G.eligible(t, [2016, 2017]), "t1718": G.eligible(t, [2017, 2018]),
          "m": G.eligible(t, [2016, 2017, 2018, 2019]), "c1920": G.eligible(t, [2019, 2020]), "c2021": G.eligible(t, [2020, 2021]),
          "self": G.eligible(t, [2018, 2019], include_self=True) & t.self_gen.astype(bool).values}
    jobs = []
    for i, r in t.iterrows():
        if r.population not in ("NR", "HH"): continue
        tasks = []
        if el["main"][i]: tasks.append(("pair", 2018, 2019, ("forward", "reverse"), "main"))
        if el["t1617"][i]: tasks.append(("pair", 2016, 2017, ("forward",), "R-T"))
        if el["t1718"][i]: tasks.append(("pair", 2017, 2018, ("forward",), "R-T"))
        if el["m"][i]: tasks.append(("multi",))
        if el["c1920"][i]: tasks.append(("pair", 2019, 2020, ("forward",), "R-C"))
        if el["c2021"][i]: tasks.append(("pair", 2020, 2021, ("forward",), "R-C"))
        if el["self"][i]: tasks.append(("pair", 2018, 2019, ("forward", "reverse"), "R-C_self"))
        if tasks: jobs.append((r.user, r.population, r.province, bool(r.self_gen), d[r.user].astype(float), temp[r.province].reindex(d.index), tasks))
    print("điểm giữ kín có việc:", len(jobs), {k: int(v.sum()) for k, v in el.items()}, flush=True)
    with Pool(8) as pool: res = pool.map(_job, jobs, chunksize=4)
    x = pd.DataFrame([r for rr in res for r in rr]); x.to_csv(CACHE, index=False, float_format="%.6g")
    print("fit xong", round(time.time() - t0), "s;", len(x), "dòng; lỗi:", int(x.get("error", pd.Series(dtype=object)).notna().sum()))


def boot_ci(v, stat, B=2000, seed=20261202):
    v = np.asarray(v); rng = np.random.default_rng(seed); n = len(v)
    bs = [stat(v[rng.integers(0, n, n)]) for _ in range(B)]
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def prov_boot_cov(g, B=2000, seed=20261206):
    by = {p: g[g.province == p].covered_cal.values for p in g.province.unique()}; ps = list(by); rng = np.random.default_rng(seed)
    bs = [np.concatenate([by[p] for p in rng.choice(ps, len(ps), replace=True)]).mean() for _ in range(B)]
    return float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def analyze():
    gate(); OUT.mkdir(parents=True, exist_ok=True)
    x = pd.read_csv(CACHE); x = x[x.method.isin(G.METHODS)] if "method" in x else x
    x = G.add_score(x)
    QG = pd.read_csv(G.R1 / "QHAT_FIXED_GOIENER.csv"); QB = pd.read_csv(U.ROOT / "prereg" / "QHAT_FIXED_N01.csv"); QB = QB[(QB.screen == "K0") & (QB.period_m == 12)]
    qg = lambda pop, pair, m, dr: float(QG[(QG.population == pop) & (QG.pair == pair) & (QG.method == m) & (QG.direction == dr)].qhat.iloc[0])
    qb = lambda m, dr: float(QB[(QB.method == m) & (QB.direction == dr)].qhat_S1.iloc[0])
    H, num, cov = [], {}, []

    def put(k, v, lab): num[k] = dict(value=float(v) if v is not None and not isinstance(v, str) else v, label=lab)

    # ---- R-H1, R-H3, R-H3b (cặp 2018–19, giữ kín) ----
    main = x[x.task == "main"].copy()
    for (pop, m, dr), g in main.groupby(["population", "method", "direction"]):
        n = len(g); k = int(g.contains0.sum()); lo, hi = U.wilson(k, n); q = qg(pop, "2018-2019", m, dr)
        g = g.assign(covered_cal=g.score <= q, minclaim_pct=q * g.h / g.E_actual * 100)
        kc = int(g.covered_cal.sum()); clo, chi = U.wilson(kc, n); plo, phi = prov_boot_cov(g); mlo, mhi = boot_ci(g.minclaim_pct.values, np.median)
        row = dict(population=pop, method=m, direction=dr, n=n, n_provinces=g.province.nunique(), coverage=k / n, wilson_lo=lo, wilson_hi=hi,
                   z_abs_median=g.z_norm.abs().median(), false_claim=g.claim.mean(), miss_upper_lt0=(g.upper < 0).mean(), qhat_fixed=q,
                   coverage_cal=kc / n, cal_wilson_lo=clo, cal_wilson_hi=chi, cal_provboot_lo=plo, cal_provboot_hi=phi,
                   minclaim_median_pct=g.minclaim_pct.median(), minclaim_q25_pct=g.minclaim_pct.quantile(.25), minclaim_q75_pct=g.minclaim_pct.quantile(.75),
                   minclaim_boot_lo=mlo, minclaim_boot_hi=mhi, placebo_savings_median_pct=(g.savings / g.E_actual * 100).median(),
                   qhat_needed_heldout=U.conformal_q(g.score.values, G.LEV))
        cov.append(row)
        H.append(dict(hyp="R-H1", population=pop, method=m, direction=dr, stat="wilson_hi", value=hi, coverage=k / n, n=n, pass_=hi < 0.70))
        H.append(dict(hyp="R-H3", population=pop, method=m, direction=dr, stat="coverage_cal", value=kc / n, ci_lo=clo, ci_hi=chi, provboot_lo=plo, provboot_hi=phi,
                      n=n, pass_=0.90 <= kc / n <= 0.98, primary=m == "ASH"))
        H.append(dict(hyp="R-H3b", population=pop, method=m, direction=dr, stat="minclaim_median_pct", value=row["minclaim_median_pct"], ci_lo=mlo, ci_hi=mhi,
                      q25=row["minclaim_q25_pct"], q75=row["minclaim_q75_pct"], n=n, pass_=row["minclaim_median_pct"] >= 15, primary=m == "ASH"))
        b = f"repl.{pop}.{dr}.12.{m}"
        for kk in ("n", "coverage", "wilson_lo", "wilson_hi", "coverage_cal", "cal_wilson_lo", "cal_wilson_hi", "cal_provboot_lo", "cal_provboot_hi", "minclaim_median_pct",
                   "minclaim_q25_pct", "minclaim_q75_pct", "minclaim_boot_lo", "minclaim_boot_hi", "qhat_fixed"):
            put(f"{b}.{kk}", row[kk], "confirmatory")
        for kk in ("z_abs_median", "false_claim", "miss_upper_lt0", "placebo_savings_median_pct", "qhat_needed_heldout"):
            put(f"{b}.{kk}", row[kk], "prespecified-descriptive")
    pd.DataFrame(cov).to_csv(OUT / "coverage_heldout_main.csv", index=False, float_format="%.5f")
    Hd = pd.DataFrame(H); Hd.to_csv(G.R1 / "h_tests_repl.csv", index=False, float_format="%.5f")

    # ---- R-X: q̂ BDG2 áp nguyên vào NR (và HH, báo kèm) ----
    rx = []
    for (pop, m, dr), g in main.groupby(["population", "method", "direction"]):
        q = qb(m, dr); kc = int((g.score <= q).sum()); n = len(g); lo, hi = U.wilson(kc, n); mc = q * g.h / g.E_actual * 100
        rx.append(dict(population=pop, method=m, direction=dr, n=n, qhat_bdg2=q, coverage_cal=kc / n, wilson_lo=lo, wilson_hi=hi, minclaim_median_pct=mc.median()))
        put(f"repl.RX.{pop}.{dr}.{m}.coverage_cal", kc / n, "prespecified-descriptive")
    pd.DataFrame(rx).to_csv(OUT / "R-X.csv", index=False, float_format="%.5f")

    # ---- R-T: q̂ (y−1, y) khám phá → cặp (y, y+1) giữ kín, xuôi ----
    rt = []
    for (learn, apply_) in (("2015-2016", "2016-2017"), ("2016-2017", "2017-2018"), ("2017-2018", "2018-2019")):
        a = x[(x.pair == apply_) & (x.direction == "forward") & x.task.isin(["R-T", "main"])]
        for (pop, m), g in a.groupby(["population", "method"]):
            try: q = qg(pop, learn, m, "forward")
            except IndexError: continue
            n = len(g); kn = int(g.contains0.sum()); kc = int((g.score <= q).sum()); lo, hi = U.wilson(kc, n)
            rt.append(dict(population=pop, method=m, learn_pair_explore=learn, apply_pair_heldout=apply_, n=n, coverage_nominal=kn / n, qhat_learn=q,
                           coverage_cal=kc / n, wilson_lo=lo, wilson_hi=hi, qhat_needed_heldout=U.conformal_q(g.score.values, G.LEV)))
            put(f"repl.RT.{pop}.{apply_}.{m}.coverage_cal", kc / n, "prespecified-descriptive")
    pd.DataFrame(rt).to_csv(OUT / "R-T.csv", index=False, float_format="%.5f")

    # ---- R-M: baseline 1/2/3 năm → 2019 (cùng tập điểm) ----
    rm = []
    mm = x[x.task.astype(str).str.startswith("R-M")]
    for (pop, task, m), g in mm.groupby(["population", "task", "method"]):
        n = len(g); k = int(g.contains0.sum()); lo, hi = U.wilson(k, n); q = U.conformal_q(g.score.values, G.LEV); mc = q * g.h / g.E_actual * 100
        rm.append(dict(population=pop, baseline=task, method=m, n=n, coverage=k / n, wilson_lo=lo, wilson_hi=hi, qhat_needed=q, minclaim_median_pct=mc.median(),
                       minclaim_q25_pct=mc.quantile(.25), minclaim_q75_pct=mc.quantile(.75), z_abs_median=g.z_norm.abs().median()))
        put(f"repl.RM.{pop}.{task}.{m}.coverage", k / n, "prespecified-descriptive"); put(f"repl.RM.{pop}.{task}.{m}.qhat_needed", q, "prespecified-descriptive")
    pd.DataFrame(rm).to_csv(OUT / "R-M.csv", index=False, float_format="%.5f")

    # ---- R-C: thay đổi đã biết ----
    rc = []
    cc = x[x.task.isin(["R-C", "R-C_self"])]
    for (task, pair, pop, m, dr), g in cc.groupby(["task", "pair", "population", "method", "direction"]):
        sp = g.savings / g.E_actual * 100; n = len(g)
        rc.append(dict(group="self-generation 2018-19" if task == "R-C_self" else f"pair {pair}", population=pop, method=m, direction=dr, n=n,
                       share_interval_excl0=1 - g.contains0.mean(), savings_pct_q10=sp.quantile(.1), savings_pct_q25=sp.quantile(.25), savings_pct_median=sp.median(),
                       savings_pct_q75=sp.quantile(.75), savings_pct_q90=sp.quantile(.9)))
    pd.DataFrame(rc).to_csv(OUT / "R-C.csv", index=False, float_format="%.5f")
    json.dump(num, open(G.R1 / "numbers_repl.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(Hd.to_string()); print(pd.DataFrame(rx).round(3).to_string()); print(pd.DataFrame(rt).round(3).to_string())
    print(pd.DataFrame(rm).round(3).to_string()); print(pd.DataFrame(rc).round(2).to_string())


if __name__ == "__main__":
    dict(fit=fit, analyze=analyze)[sys.argv[1]]()
