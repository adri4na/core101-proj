"""
Combine every raw CSV in data/ into analysis-ready files (needs pandas).

    python combine_data.py                 # real data only
    python combine_data.py --include-test  # also --dev / --fast / --simulate runs

Writes to analysis/:
  all_trials.csv          every trial of every experiment, ONE ROW PER TRIAL
                          (long format; filter on the `experiment` column)
  participant_summary.csv one row per participant x experiment (go/no-go tasks):
                          accuracy, false-alarm rates, hit RTs, exclusion flag
"""
import argparse
import glob

import pandas as pd

import config as C

KEY_CONDITIONS = ["target", "potential", "no_potential"]


def summarise(df):
    rows = []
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

    out = C.ROOT / "analysis"
    out.mkdir(exist_ok=True)
    df.to_csv(out / "all_trials.csv", index=False)
    summ = summarise(df)
    summ.to_csv(out / "participant_summary.csv", index=False)
    print(f"{len(df)} trials, {df.participant_id.nunique()} participants, "
          f"experiments: {sorted(df.experiment.unique())}\n-> {out}")


if __name__ == "__main__":
    main()
