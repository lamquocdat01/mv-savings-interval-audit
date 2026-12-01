"""N01 P7 — Hình 7 (PDF vector + CSV): coverage danh nghĩa và sau phóng, ASHRAE-14, 12 tháng, xuôi/ngược, cho BDG2 giữ kín, GoiEner NR, GoiEner HH, EWELD.
Chỉ đọc bảng đã lưu (P2/coverage_holdout.csv, R1/heldout/coverage_heldout_main.csv, R1/eweld/eweld_coverage.csv). Không tính mới ngoài Wilson của các tỉ lệ đã có."""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import p1_common as U

R = U.ROOT; F = R / "P3" / "figs"
plt.rcParams.update({"pdf.fonttype": 42, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def rows():
    out = []
    b = pd.read_csv(R / "P2" / "coverage_holdout.csv"); b = b[(b.set == "holdout_pooled") & (b.period_m == 12) & (b.method == "ASH")]
    for r in b.itertuples():
        out.append(dict(dataset="BDG2\nbuildings", direction=r.direction, n=int(r.n), nominal=r.coverage, nom_lo=r.wilson_lo, nom_hi=r.wilson_hi,
                        inflated=r.coverage_cal, inf_lo=r.cal_wilson_lo, inf_hi=r.cal_wilson_hi, factor="BDG2 exploration", label="confirmatory"))
    g = pd.read_csv(R / "R1" / "heldout" / "coverage_heldout_main.csv"); g = g[g.method == "ASH"].sort_values("population", ascending=False)
    for r in g.itertuples():
        out.append(dict(dataset="GoiEner\n" + ("non-res. points" if r.population == "NR" else "households"), direction=r.direction, n=int(r.n),
                        nominal=r.coverage, nom_lo=r.wilson_lo, nom_hi=r.wilson_hi, inflated=r.coverage_cal, inf_lo=r.cal_wilson_lo, inf_hi=r.cal_wilson_hi,
                        factor="GoiEner exploration provinces", label="confirmatory (replication)"))
    e = pd.read_csv(R / "R1" / "eweld" / "eweld_coverage.csv"); e = e[e.method == "ASH"]
    for r in e.itertuples():
        out.append(dict(dataset="EWELD\none city", direction=r.direction, n=int(r.n), nominal=r.coverage, nom_lo=r.wilson_lo, nom_hi=r.wilson_hi,
                        inflated=r.coverage_cal_bdg2, inf_lo=r.cal_wilson_lo, inf_hi=r.cal_wilson_hi, factor="BDG2 exploration (unchanged)", label="descriptive, single city"))
    return pd.DataFrame(out)


if __name__ == "__main__":
    d = rows(); order = list(dict.fromkeys(d.dataset))
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.3), sharey=True)
    for ax, dr in zip(axs, ("forward", "reverse")):
        g = d[d.direction == dr].set_index("dataset").reindex(order); x = np.arange(len(order))
        ax.axhspan(90, 98, color="#dddddd", zorder=0, label="pre-specified range 90–98%"); ax.axhline(95, color="k", ls="--", lw=.7, label="nominal 95%")
        for off, col, key, lab in ((-.18, "#9ecae1", "nominal", "nominal interval"), (.18, "#1b6ca8", "inflated", "inflated interval")):
            lo, hi = "nom" if key == "nominal" else "inf", None
            ax.bar(x + off, g[key] * 100, width=.34, color=col, label=lab, zorder=2)
            ax.errorbar(x + off, g[key] * 100, yerr=[(g[key] - g[f"{lo}_lo"]) * 100, (g[f"{lo}_hi"] - g[key]) * 100], fmt="none", ecolor="k", lw=.7, capsize=2, zorder=3)
        ax.set_xticks(x); ax.set_xticklabels([f"{o}\nn={int(g.loc[o, 'n'])}" for o in order], fontsize=8); ax.set_title(f"{dr.capitalize()} direction", fontsize=9)
        ax.set_ylim(0, 102)
    axs[0].set_ylabel("Placebo coverage (%)")
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, .08, 1, 1))
    fig.savefig(F / "fig7_replication.pdf"); fig.savefig(F / "fig7_replication.png", dpi=200); plt.close(fig)
    d.assign(dataset=d.dataset.str.replace("\n", " ")).to_csv(F / "fig7_replication.csv", index=False, float_format="%.5f"); print(d.round(3).to_string())
