"""
Combine every raw CSV in data/ into analysis-ready files (needs pandas).

    python combine_data.py                 # real data only
    python combine_data.py --include-test  # also --dev / --fast / --simulate runs

Writes to analysis/:
  all_trials.csv          every trial of every experiment, ONE ROW PER TRIAL
                          (long format; filter on the `experiment` column)
  participant_summary.csv one row per participant x experiment (go/no-go tasks):
                          accuracy, false-alarm rates, hit RTs, exclusion flag
  exp6_summary.csv        Experiment 6 target trials: n, accuracy, mean correct RT
  exp6_rt.png             bar chart of that mean RT, potential vs no potential

Raw files in data/ are only read. A session counts for Experiment 6 when it
has all 128 trials. Shorter files (stopped early) stay in all_trials.csv only.
"""
import argparse
import glob
import math
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

import tetris.scripts.experiment_config as C

KEY_CONDITIONS = ["target", "potential", "no_potential"]
EXP6_N_TRIALS = 128
EXP6_CONDITIONS = ("potential", "no_potential")


def _font(size):
    for path in (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def exp6_summary(df):
    """Target trials from complete Experiment 6 sessions.

    Mean RT uses correct colour responses only. Accuracy uses every target trial.
    """
    if "prime_or_target" not in df.columns or (df.experiment == "exp6").sum() == 0:
        return pd.DataFrame()
    exp6 = df[df.experiment == "exp6"]
    counts = exp6.groupby(["participant_id", "session_id"]).size()
    complete = counts[counts >= EXP6_N_TRIALS].reset_index()[["participant_id", "session_id"]]
    if complete.empty:
        return pd.DataFrame()
    targets = exp6.merge(complete, on=["participant_id", "session_id"])
    targets = targets[targets.prime_or_target == "target"].copy()
    targets["rt_ms"] = pd.to_numeric(targets["rt_ms"], errors="coerce")
    targets["correct"] = pd.to_numeric(targets["correct"], errors="coerce")
    rows = []
    for (pid, sid), session in targets.groupby(["participant_id", "session_id"], sort=False):
        for condition in EXP6_CONDITIONS:
            group = session[session.condition == condition]
            correct = group[group.correct == 1]
            rows.append(dict(
                participant_id=pid,
                session_id=sid,
                condition=condition,
                n=int(len(group)),
                n_correct=int(len(correct)),
                accuracy=round(float(group.correct.mean()), 3) if len(group) else None,
                mean_rt_correct_ms=round(float(correct.rt_ms.mean()), 1) if len(correct) else None,
            ))
    return pd.DataFrame(rows)


def plot_exp6_rt(summary, path):
    """Two bars: mean correct RT for potential and no potential."""
    means = []
    for condition in EXP6_CONDITIONS:
        values = summary.loc[summary.condition == condition, "mean_rt_correct_ms"].dropna()
        means.append(float(values.mean()) if len(values) else 0.0)
    labels = ["Potential", "No potential"]
    colours = [(150, 150, 150), (255, 255, 255)]

    width, height = 720, 480
    left, right, top, bottom = 90, 40, 70, 80
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    title_font, label_font, tick_font = _font(22), _font(18), _font(15)
    draw.text((width / 2, 28), "Experiment 6: mean correct response time",
              font=title_font, fill=(30, 30, 30), anchor="mm")

    plot_w = width - left - right
    plot_h = height - top - bottom
    origin = (left, height - bottom)
    peak = max(means) if max(means) > 0 else 1
    y_max = max(100, math.ceil(peak * 1.15 / 100) * 100)
    draw.line([origin, (left + plot_w, origin[1])], fill=(40, 40, 40), width=2)
    draw.line([origin, (left, top)], fill=(40, 40, 40), width=2)
    for tick in range(5):
        value = y_max * tick / 4
        y = origin[1] - plot_h * (value / y_max)
        draw.line([(left - 6, y), (left, y)], fill=(40, 40, 40), width=1)
        draw.text((left - 10, y), f"{value:.0f}", font=tick_font, fill=(40, 40, 40), anchor="rm")
    axis = Image.new("RGBA", (260, 28), (255, 255, 255, 0))
    ImageDraw.Draw(axis).text((130, 14), "Response time (ms)", font=label_font,
                              fill=(40, 40, 40), anchor="mm")
    axis = axis.rotate(90, expand=True)
    image.paste(axis, (8, top + (plot_h - axis.size[1]) // 2), axis)

    bar_w = 110
    gap = plot_w / 3
    for i, (label, mean, colour) in enumerate(zip(labels, means, colours)):
        cx = left + gap * (i + 1)
        bar_h = plot_h * (mean / y_max)
        box = [cx - bar_w / 2, origin[1] - bar_h, cx + bar_w / 2, origin[1]]
        draw.rectangle(box, fill=colour, outline=(40, 40, 40), width=2)
        draw.text((cx, origin[1] - bar_h - 14), f"{mean:.0f} ms",
                  font=label_font, fill=(30, 30, 30), anchor="mm")
        draw.text((cx, origin[1] + 28), label, font=label_font, fill=(30, 30, 30), anchor="mm")
    image.save(path)


def summarise(df):
    rows = []
    if "outcome" not in df.columns:
        return pd.DataFrame(rows)
    gn = df[df["outcome"].notna()]
    for (exp, pid, sid), g in gn.groupby(["experiment", "participant_id", "session_id"]):
        r = dict(experiment=exp, participant_id=pid, session_id=sid, n_trials=len(g),
                 accuracy=g.correct.mean())
        if "target_shape" in g:
            r["target_shape"] = g.target_shape.iloc[0]
        for c in KEY_CONDITIONS:
            r[f"acc_{c}"] = g.loc[g.condition == c, "correct"].mean()
        for c in ("potential", "no_potential"):
            sub = g[g.condition == c]
            r[f"false_alarm_rate_{c}"] = (sub.outcome == "false_alarm").mean()
        r["fa_diff_potential_minus_no"] = r["false_alarm_rate_potential"] - r["false_alarm_rate_no_potential"]
        hits = g[g.outcome == "hit"]
        for prev in ("potential", "no_potential"):
            r[f"hit_rt_after_{prev}"] = pd.to_numeric(hits.loc[hits.prev_trial_type == prev, "rt_ms"]).mean()
        # paper's criterion: must perform above 75% on every key condition
        r["exclude_acc_le_75"] = int(any(r[f"acc_{c}"] <= 0.75 for c in KEY_CONDITIONS))
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-test", action="store_true")
    args = ap.parse_args()

    files = sorted(glob.glob(str(C.DATA_DIR / "*.csv")))
    if not files:
        raise SystemExit(f"No CSV in {C.DATA_DIR}")
    df = pd.concat([pd.read_csv(f, dtype={"participant_id": str}) for f in files], ignore_index=True)
    df = df.drop(columns=["age", "gender"], errors="ignore")
    if not args.include_test:
        df = df[(df.dev_mode == 0) & (df.simulated == 0)]
    if df.empty:
        raise SystemExit("Only test data found - use --include-test to include it.")

    out = C.ROOT.parent / "analysis"
    out.mkdir(exist_ok=True)
    df.to_csv(out / "all_trials.csv", index=False)
    summ = summarise(df)
    if not summ.empty:
        summ.to_csv(out / "participant_summary.csv", index=False)
    exp6 = exp6_summary(df)
    if exp6.empty:
        print("Exp. 6: no complete session (128 trials).")
    else:
        exp6.to_csv(out / "exp6_summary.csv", index=False)
        plot_exp6_rt(exp6, out / "exp6_rt.png")
        print(exp6.to_string(index=False))
        print(f"-> {out / 'exp6_summary.csv'}")
        print(f"-> {out / 'exp6_rt.png'}")
    print(f"{len(df)} trials, {df.participant_id.nunique()} participants, "
          f"experiments: {sorted(df.experiment.unique())}\n-> {out}")


if __name__ == "__main__":
    main()