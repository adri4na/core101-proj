from pathlib import Path
import re
import pandas as pd
import matplotlib.pyplot as plt

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR.parent
PATTERN = re.compile(r"(exp_?\d+).*?_(P[A-Za-z0-9]+)", re.IGNORECASE)

rows = []
for filepath in sorted(DATA_DIR.glob("*.csv")):
    m = PATTERN.search(filepath.name)
    if not m:
        continue
    exp = m.group(1).lower().replace("_", "")
    pid = m.group(2).upper()
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]

    # Skip Experiment 6 (2AFC colour-priming logs without Go/No-Go 'outcome')
    if "outcome" not in df.columns:
        continue

    for cond in ["potential", "no_potential", "piece", "bottom_only"]:
        sub = df[df["trial_type"] == cond]
        if len(sub) > 0:
            far = (sub["outcome"] == "false_alarm").mean() * 100
            rows.append({"exp": exp, "pid": pid, "condition": cond, "far": far})

far_df = pd.DataFrame(rows)

fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), dpi=200, sharey=True)
colors = {
    "potential": "#D97706",
    "no_potential": "#64748B",
    "piece": "#94A3B8",
    "bottom_only": "#CBD5E1",
}

for ax, exp in zip(axes, ["exp1", "exp2"]):
    sub = far_df[far_df["exp"] == exp]
    piv = sub.pivot(index="pid", columns="condition", values="far")
    cols = [c for c in ["potential", "no_potential", "piece", "bottom_only"] if c in piv.columns]
    piv = piv[cols]

    piv.plot(
        kind="bar",
        ax=ax,
        color=[colors[c] for c in cols],
        edgecolor="black",
        width=0.72,
    )
    for container in ax.containers:
        ax.bar_label(container, fmt="%.1f", fontsize=8, padding=2)

    ax.set_title(f"{exp.upper()} False-Alarm Rate per Subject", fontweight="bold")
    ax.set_ylabel("False-Alarm Rate (%)")
    ax.set_xlabel("Participant")
    ax.set_ylim(0, 24.5)
    ax.tick_params(axis="x", rotation=0)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(title="Condition", fontsize=8.5)

plt.tight_layout()
plt.savefig(SCRIPT_DIR / "far_per_subject.png", dpi=200)
plt.show()