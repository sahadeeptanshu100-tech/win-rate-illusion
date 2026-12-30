"""Draws figure.png from the CSV files in results/."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, pandas as pd
INK, MUTED, GRID, BLUE, BG = "#1f1f1d", "#6b6a64", "#e6e5df", "#2a78d6", "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.labelcolor": INK})
fig, ax = plt.subplots(1, 2, figsize=(11, 6.6), sharex=True, sharey=True, facecolor=BG)
for a, (f, t) in zip(ax, [("large_500_stocks_2013_2018", "505 stocks, 2013 to early 2018"),
                          ("recent_30_stocks_2023_2026", "30 stocks, 2023 to 2026")]):
    d = pd.read_csv(f"results/{f}.csv")
    a.set_facecolor(BG); a.grid(color=GRID, lw=.8); a.set_axisbelow(True)
    a.plot([20, 100], [20, 100], color=MUTED, lw=1.2, ls="--")
    a.scatter(d.control_win, d.win, s=48, color=BLUE, alpha=.6, edgecolor=BG, lw=.8)
    a.set_title(f"{t}\ncorrelation {d.win.corr(d.control_win):.2f}", loc="left", fontsize=11.5)
    a.set(xlim=(20, 100), ylim=(20, 100), aspect="equal", xlabel="Random stocks, same days: trades won (%)")
    a.tick_params(length=0, colors=MUTED)
    for s in a.spines.values(): s.set_visible(False)
    a.text(72, 62, "dashed line:\nsignal adds nothing", color=MUTED, fontsize=10, va="top")
ax[0].set_ylabel("Chart signal: trades won (%)")
fig.suptitle("A chart signal wins about as often as random picks with the same exits", x=.055, ha="left", fontsize=15, fontweight="bold", y=.98)
fig.text(.055, .015, "Each dot is one of 240 rules: 6 entry signals x 40 combinations of target, stop and holding time. Costs 0.10% a round trip.", color=MUTED, fontsize=9.5)
fig.tight_layout(rect=(.02, .055, 1, .95)); fig.savefig("figure.png", dpi=170, facecolor=BG)
