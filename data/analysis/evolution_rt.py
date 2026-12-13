from pathlib import Path
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR.parent
PATTERN = re.compile(r"(exp_?\d+).*?_(P[A-Za-z0-9]+)", re.IGNORECASE)


def spread_y(vals, min_gap=12.0):
    """Slightly separate text label y-positions if two participants have nearly identical RTs."""
    order = np.argsort(vals)
    adjusted = np.array(vals, dtype=float)
    for i in range(1, len(order)):
        prev_idx, curr_idx = order[i - 1], order[i]
        if adjusted[curr_idx] - adjusted[prev_idx] < min_gap:
            adjusted[curr_idx] = adjusted[prev_idx] + min_gap
    return adjusted


rt_rows = []
for filepath in sorted(DATA_DIR.glob("*.csv")):
    m = PATTERN.search(filepath.name)
    if not m:
        continue
    exp = m.group(1).lower().replace("_", "")
    pid = m.group(2).upper()
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]

    if "outcome" not in df.columns:
        continue

    # Reaction times on correct Target hits, split by preceding distractor type
    hits = df[(df["trial_type"] == "target") & (df["outcome"] == "hit")]
    for prev in ["no_potential", "potential"]:
        sub_rt = hits[hits["prev_trial_type"] == prev]["rt_ms"].dropna()
        if len(sub_rt) > 0:
            rt_rows.append({"exp": exp, "pid": pid, "prev_trial": prev, "mean_rt": sub_rt.mean()})

rt_df = pd.DataFrame(rt_rows)

fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), dpi=200, sharey=True)

for ax, exp in zip(axes, ["exp1", "exp2"]):
    sub = rt_df[rt_df["exp"] == exp]
    piv = sub.pivot(index="pid", columns="prev_trial", values="mean_rt")[["no_potential", "potential"]]

    left_y = spread_y(piv["no_potential"].values, min_gap=12.0)
    right_y = spread_y(piv["potential"].values, min_gap=12.0)

    for idx, (pid, row) in enumerate(piv.iterrows()):
        y_vals = [row["no_potential"], row["potential"]]
        line, = ax.plot([0, 1], y_vals, marker="o", markersize=8, linewidth=2.2, label=pid)
        c = line.get_color()
        ax.text(-0.06, left_y[idx], f"{pid}: {y_vals[0]:.0f} ms", ha="right", va="center", fontsize=8.5, color=c, fontweight="bold")
        ax.text(1.06, right_y[idx], f"{pid}: {y_vals[1]:.0f} ms", ha="left", va="center", fontsize=8.5, color=c, fontweight="bold")

    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Target after\nNo-Potential", "Target after\nPotential"], fontweight="bold")
    ax.set_xlim(-0.62, 1.62)
    #ax.set_ylim(395, 585)
    ax.set_title(f"{exp.upper()} Target Reaction Time per Subject", fontweight="bold", pad=28)
    ax.set_ylabel("Mean Target Hit RT (ms)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=4, frameon=True, fontsize=8)

plt.tight_layout()
plt.savefig(SCRIPT_DIR / "target_rt_two_dot.png", dpi=200)
plt.show()