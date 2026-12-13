from pathlib import Path
import re
import pandas as pd
import matplotlib.pyplot as plt

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR.parent

# Case-insensitive pattern matching expX and _P### anywhere in the filename
PATTERN = re.compile(r"(exp_?\d+).*?_(P[A-Za-z0-9]+)", re.IGNORECASE)

rows = []
for filepath in sorted(DATA_DIR.glob("*.csv")):
    m = PATTERN.search(filepath.name)
    if not m:
        print(f"Skipping non-matching file: {filepath.name}")
        continue
    #print(filepath.name)
    exp = m.group(1).lower().replace("_", "")
    pid = m.group(2).upper()
    df = pd.read_csv(filepath)
    df.columns = [c.strip().lower() for c in df.columns]

    # Skip non-Go/No-Go files (such as Experiment 6 colour-priming logs)
    if "outcome" not in df.columns:
        print(f"Skipping {filepath.name} (2AFC priming task, no Go/No-Go 'outcome' column)")
        continue

    for cond in ["potential", "no_potential", "piece"]:#, "bottom_only"]:
        sub = df[df["trial_type"] == cond]
        if len(sub) > 0:
            far = (sub["outcome"] == "false_alarm").mean() * 100
            rows.append({"exp": exp, "pid": pid, "condition": cond, "far": far})

results = pd.DataFrame(rows)

print("=== Participant False-Alarm Rate (FAR %) ===")
print(results.pivot_table(index=["exp", "pid"], columns="condition", values="far").round(2))

print("\n=== Group Mean FAR (%) ===")
means = results.groupby(["exp", "condition"])["far"].mean().unstack()
print(means.round(2))

fig, axes = plt.subplots(1, 2, figsize=(9, 4), sharey=True)
for ax, exp in zip(axes, ["exp4", "exp5"]):
    if exp in means.index:
        exp_means = means.loc[exp].dropna()
        exp_means.plot(
            kind="bar",
            ax=ax,
            color=["#D97706", "#64748B", "#94A3B8", "#CBD5E1"],
            edgecolor="black",
        )
        ax.set_title(f"{exp.upper()} Mean False-Alarm Rate")
        ax.set_ylabel("False-Alarm Rate (%)")
        ax.set_xlabel("")
        ax.tick_params(axis="x", rotation=20)

plt.tight_layout()
plt.savefig(SCRIPT_DIR / "simple_far_plot.png", dpi=200)
plt.show()