"""N01 P6 Việc 1.3 — đếm (không fit, không so mức tiêu thụ): số điểm theo quần thể × cặp năm × phần chia, qua từng bước lọc. Ghi R1/goiener_counts.csv."""
import numpy as np, pandas as pd
import p6_common as G

SETS = [(2014, 2015), (2015, 2016), (2016, 2017), (2017, 2018), (2018, 2019), (2019, 2020), (2020, 2021), (2021, 2022), (2016, 2017, 2018, 2019)]

if __name__ == "__main__":
    t = G.table(); rows = []
    cs = pd.to_datetime(t.contract_start_date, errors="coerce"); ce = pd.to_datetime(t.contract_end_date, errors="coerce")
    for ys in SETS:
        l2 = np.ones(len(t), bool)
        for y in ys: l2 &= t[f"L2_{y}"].astype(bool).values
        noself = l2 & ~t.self_gen.astype(bool).values; wx = noself & t.has_weather.values; fin = G.eligible(t, list(ys))
        for (role, pop), idx in t.groupby(["role", "population"]).groups.items():
            i = t.index.isin(idx)
            rows.append(dict(years="-".join(map(str, ys)), role=role, population=pop, n_points=int(i.sum()), L2_all_years=int((l2 & i).sum()),
                             no_self_gen=int((noself & i).sum()), with_weather=int((wx & i).sum()), final_no_contract_boundary=int((fin & i).sum()),
                             self_gen_L2=int((l2 & i & t.self_gen.astype(bool).values).sum()), provinces_final=int(t[fin & i].province.nunique()),
                             hourly_missing_median_first_year=float(t.loc[i, f"miss_{ys[0]}"].median())))
    c = pd.DataFrame(rows); c.to_csv(G.R1 / "goiener_counts.csv", index=False)
    print(c[c.population.isin(["NR", "HH"])].pivot_table(index="years", columns=["population", "role"], values="final_no_contract_boundary").to_string())
    print(c[(c.years == "2018-2019")].to_string(index=False))
