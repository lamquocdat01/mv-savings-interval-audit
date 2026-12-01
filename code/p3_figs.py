"""N01 P3 Việc 2 — 6 hình (PDF vector + CSV) vào P3/figs/. Chỉ đọc file kết quả đã có (P1/P2), không fit lại."""
import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from scipy import stats
import p1_common as U

R = U.ROOT; F = R / "P3" / "figs"; P2 = R / "P2"
plt.rcParams.update({"pdf.fonttype": 42, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
MCOL = {"ASH": "#1b6ca8", "NW": "#d1495b", "BAY": "#2a9d4b"}; MLAB = {"ASH": "ASHRAE-14", "NW": "Newey–West", "BAY": "Bayesian AR(1)"}
N = json.load(open(P2 / "numbers.json", encoding="utf-8")); v = lambda k: N[k]["value"]


def save(fig, name, df):
    fig.savefig(F / f"{name}.pdf"); fig.savefig(F / f"{name}.png", dpi=200); plt.close(fig); df.to_csv(F / f"{name}.csv", index=False, float_format="%.5f")


def fig1():
    fig, ax = plt.subplots(figsize=(7.0, 3.3)); ax.axis("off"); ax.set_xlim(0, 10.3); ax.set_ylim(0, 4.2)
    def box(x, y, w, h, t, c):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=c, ec="k", lw=.6)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8)
    ax.text(0.1, 3.95, "(a) Two-direction placebo design", fontsize=8, weight="bold")
    box(0.1, 3.05, 2.3, 0.6, "2016: baseline", "#cfe3f3"); box(2.5, 3.05, 2.3, 0.6, "2017: reporting\n(3/6/12 months)", "#f6d8cf")
    ax.text(4.85, 3.35, "fwd.", fontsize=8, va="center")
    box(0.1, 2.3, 2.3, 0.6, "2016: reporting\n(3/6/12 months)", "#f6d8cf"); box(2.5, 2.3, 2.3, 0.6, "2017: baseline", "#cfe3f3")
    ax.text(4.85, 2.6, "rev.", fontsize=8, va="center")
    ax.text(0.1, 1.85, "No intervention recorded in either year.\nPlacebo savings = predicted − metered.\nA calibrated 95 % interval should contain 0\nfor about 95 % of buildings.", fontsize=8, va="top")
    ax.text(5.5, 3.95, "(b) Data split and protocol", fontsize=8, weight="bold")
    def box2(x, y, w, h, t, c):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=c, ec="k", lw=.6)); ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8)
    box2(5.5, 2.95, 2.25, 0.8, "BDG2: 9 exploration\nsites (method\ndevelopment)", "#e8e8e8"); box2(7.85, 2.95, 2.25, 0.8, "BDG2: held-out\nsites (Bull,\nGator, Lamb)", "#fff2c2")
    box2(5.5, 2.05, 2.25, 0.7, "UCI: exploration\nhalf (hash split)", "#e8e8e8"); box2(7.85, 2.05, 2.25, 0.7, "UCI: held-out\nhalf", "#fff2c2")
    box2(6.45, 0.95, 2.7, 0.7, "Preregistration hashed;\nfactor q̂ fixed", "#d9ead3")
    ax.annotate("", xy=(7.5, 1.65), xytext=(6.6, 2.05), arrowprops=dict(arrowstyle="->", lw=.7)); ax.annotate("", xy=(8.9, 2.05), xytext=(8.3, 1.65), arrowprops=dict(arrowstyle="->", lw=.7))
    ax.text(5.5, 0.7, "Held-out series opened only after the hash;\nno amendments.", fontsize=8, va="top")
    save(fig, "fig1_design", pd.DataFrame([dict(element="design schematic", source="P2/PREREG, P0/SITE_SPLIT, P1/UCI_SPLIT")]))


def fig2():
    d = pd.read_csv(P2 / "fig_coverage_by_period.csv"); d["set"] = d.set.map({"khám phá": "exploration", "giữ kín": "held-out"})
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.4), sharey=True)
    for ax, dr in zip(axs, ("forward", "reverse")):
        for i, ((m, st), g) in enumerate(d[d.direction == dr].groupby(["method", "set"])):
            g = g.sort_values("period_m"); off = (i - 2.5) * 0.18
            ax.errorbar(g.period_m + off, g.coverage * 100, yerr=[(g.coverage - g.wilson_lo) * 100, (g.wilson_hi - g.coverage) * 100], color=MCOL[m],
                        marker="o" if st == "held-out" else "s", mfc="white" if st == "exploration" else MCOL[m], ls="-" if st == "held-out" else ":", capsize=2, lw=.9, ms=3.5,
                        label=f"{MLAB[m]} · {st}")
        ax.axhline(95, c="k", ls="--", lw=.7); ax.axhline(70, c="grey", ls=":", lw=.7); ax.set_xticks([3, 6, 12]); ax.set_xlabel("Reporting period (months)"); ax.set_title(dr.capitalize())
        ax.set_ylim(0, 100)
    axs[0].set_ylabel("Coverage of nominal 95 % interval (%)"); h, l = axs[1].get_legend_handles_labels(); fig.legend(h, l, fontsize=8, ncol=3, loc="lower center", frameon=False)
    fig.tight_layout(rect=(0, 0.17, 1, 1)); save(fig, "fig2_coverage_by_period", d)


def fig3():
    z = pd.read_csv(P2 / "fig_z_holdout.csv"); xs = np.linspace(-10, 10, 300)
    fig, axs = plt.subplots(1, 3, figsize=(7.0, 2.3), sharey=True)
    for ax, m in zip(axs, ["ASH", "NW", "BAY"]):
        for dr, c in (("forward", "#555"), ("reverse", "#bbb")):
            ax.hist(z[(z.method == m) & (z.direction == dr)].z.clip(-15, 15), bins=np.arange(-15, 15.1, 1.5), density=True, alpha=.6, color=c, label=dr)
        ax.plot(xs, stats.norm.pdf(xs), color=MCOL[m], lw=1.2, label="N(0,1)"); ax.set_title(MLAB[m]); ax.set_xticks([-10, 0, 10])
    axs[0].set_ylabel("Density"); axs[0].legend(fontsize=8); fig.supxlabel("Standardised placebo savings z (values clipped at ±15)", fontsize=8)
    fig.tight_layout(); save(fig, "fig3_z_distribution", z)


def fig4():
    g1 = U.read_csv(U.P1 / "g1_coverage.csv"); g1 = g1[(g1.version == "raw") & (g1.rule == "L2") & (g1.period_m == 12) & g1.method.isin(["ASH", "NW", "BAY"])]
    c = pd.read_csv(P2 / "coverage_holdout.csv"); c = c[(c.set == "holdout_pooled") & (c.period_m == 12) & c.method.isin(["ASH", "NW", "BAY"])]
    rows = []
    for st, d in (("exploration", g1), ("held-out", c)):
        for r in d.itertuples():
            rows.append(dict(set=st, direction=r.direction, method=r.method, below_lower=r.false_claim, covered=r.coverage, above_upper=r.miss_upper_lt0))
    t = pd.DataFrame(rows)
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.8), sharex=True)
    for ax, st in zip(axs, ("exploration", "held-out")):
        d = t[t.set == st].sort_values(["method", "direction"]).reset_index(drop=True); labels = []
        for i, r in enumerate(d.itertuples()):
            ax.barh(i, -r.below_lower * 100, color="#d1495b", label="metered below interval\n(spurious savings claim)" if i == 0 else None)
            ax.barh(i, r.above_upper * 100, color="#1b6ca8", label="metered above interval\n(consumption increase)" if i == 0 else None)
            labels.append(f"{MLAB[r.method]} · {r.direction}")
        ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=8); ax.axvline(0, c="k", lw=.6); ax.invert_yaxis()
        n = int(g1.n.iloc[0]) if st == "exploration" else int(c.n.iloc[0])
        ax.set_title(f"({'a' if st == 'exploration' else 'b'}) {st.capitalize()} (n = {n}; {'exploratory' if st == 'exploration' else 'descriptive'})", fontsize=8)
        ax.set_xlabel("% of buildings outside the interval", fontsize=8)
        ax.set_xlim(-50, 50); ax.set_xticks([-40, -20, 0, 20, 40]); ax.set_xticklabels(["40", "20", "0", "20", "40"])
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, [x.replace(chr(10), " ") for x in l], loc="lower center", ncol=2, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); save(fig, "fig4_miss_direction", t)


def fig5():
    d = pd.read_csv(P2 / "fig_minclaim_by_period.csv"); d["set"] = d.set.map({"khám phá": "exploration", "giữ kín": "held-out"})
    imp = pd.read_csv(P2 / "sub_implant.csv"); imp = imp[imp.method == "ASH"]
    pw = pd.concat([pd.DataFrame([dict(implant=0, raw=imp.placebo_claim_raw.iloc[0], calibrated=imp.placebo_claim_cal.iloc[0])]),
                    pd.DataFrame(dict(implant=imp.implant_frac * 100, raw=imp.claim_rate_raw, calibrated=imp.claim_rate_cal))])
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.6))
    for (st, dr), g in d.groupby(["set", "direction"]):
        g = g.sort_values("period_m"); axs[0].plot(g.period_m, g.minclaim_median_pct, marker="o" if st == "held-out" else "s", ls="-" if st == "held-out" else ":", label=f"{st} · {dr}")
    axs[0].set_xticks([3, 6, 12]); axs[0].set_xlabel("Reporting period (months)"); axs[0].set_ylabel("Minimum claimable savings\n(median, % of period consumption)"); axs[0].set_ylim(0, 40)
    axs[0].legend(fontsize=8, loc="lower center", ncol=2, frameon=False); axs[0].set_title("(a) ASHRAE-14, fixed inflation factor", fontsize=8)
    axs[1].plot(pw.implant, pw.raw * 100, "o-", color="#d1495b", label="nominal interval"); axs[1].plot(pw.implant, pw.calibrated * 100, "s-", color="#1b6ca8", label="inflated interval")
    axs[1].set_xlabel("Implanted savings (% of consumption)"); axs[1].set_ylabel("Buildings with lower bound > 0 (%)"); axs[1].set_ylim(0, 100)
    axs[1].set_title("(b) Claim rate (held-out, forward, 12 months)", fontsize=8); axs[1].legend(fontsize=8)
    fig.tight_layout(); save(fig, "fig5_minclaim_power", pd.concat([d.assign(panel="a"), pw.assign(panel="b")]))


def fig6():
    q = pd.read_csv(P2 / "fig_qhat_yearpairs.csv"); q["set"] = q.set.map({"khám phá": "exploration", "giữ kín": "held-out"})
    fig, ax = plt.subplots(figsize=(7.0, 2.4)); pairs = list(dict.fromkeys(q.pair))
    for i, (st, g) in enumerate(q.groupby("set")):
        g = g.set_index("pair").reindex(pairs); ax.bar(np.arange(len(pairs)) + (i - .5) * .38, g.qhat_S1, width=.38, label=st, color="#999" if st == "exploration" else "#1b6ca8")
    ax.set_xticks(range(len(pairs))); ax.set_xticklabels([p.replace("→", "→\n") for p in pairs], fontsize=8); ax.set_ylabel("Factor q̂ (ASHRAE-14)")
    ax.set_xlabel("Baseline year → reporting year (UCI, 12-month placebo)"); ax.legend(fontsize=8, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False); fig.tight_layout(); save(fig, "fig6_qhat_yearpairs", q)


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4, fig5, fig6): f()
    print("ok")
