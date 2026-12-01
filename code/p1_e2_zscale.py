"""Bổ sung E2 (lệch thiết kế): thang |z| = |c|/(h/q) — trung vị |z| (đúng ≈ 0,674 nếu khoảng đúng) và tỉ lệ = trung vị|z|/0,674. KHÁM PHÁ."""
import numpy as np, pandas as pd
import p1_common as U, p1_m1 as M
rows = []
for ver, rule in M.COMBOS_SINGLE:
    x = M.load(ver, rule)
    for (dr, per, m), g in x.groupby(["direction", "period_m", "method"]):
        z = (g.c / (g.h / g.q)).abs()
        rows.append(dict(version=ver, rule=rule, direction=dr, period_m=per, method=m, n=len(g), median_abs_z=z.median(),
                         scale_vs_nominal=z.median() / 0.6745, frac_abs_z_gt_1_96=(z > 1.959964).mean()))
d = pd.DataFrame(rows); U.write_csv(d, U.P1 / "e2_zscale.csv", float_format="%.4f")
print(d[(d.period_m == 12)].round(3).to_string())
