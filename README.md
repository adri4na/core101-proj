# Guan & Firestone (2020) – replication of Experiments 4 and 5 (Expyriment)

## Install & run
```
pip install -r requirements.txt
python exp4.py                 # Experiment 4 alone
python exp5.py                 # Experiment 5 alone
python main.py                 # ALL experiments found in the folder, one session
python main.py --experiments exp4 exp5 --shuffle
```
Useful flags: `--participant 12`, `--dev` (windowed), `--no-opengl` (if the window fails to open),
`--simulate --fast` (fake participant, 10x faster: tests the whole pipeline, flagged in the CSV),
`--target square|circle` (Exp. 5; default = odd participant number → square, even → circle).
ESC opens Expyriment's quit menu.

## Files
| file | role |
|---|---|
| `config.py` | timings (600 ms / 1200 ms / 200 ms feedback), sizes, trial counts, folders |
| `stimuli_factory.py` | draws every stimulus (squares + tetrominoes, circle halves). **Peers should reuse it for Exp. 1–3** |
| `gonogo.py` | Go/No-Go engine, trial sequencing, instructions, simulated participant |
| `common.py` | session, CSV logger, end screen with save buttons, launcher |
| `exp4.py`, `exp5.py` | the two experiments (96 and 120 trials) |
| `exp_template.py` | copy to `exp1.py`, `exp2.py`, `exp3a.py`, `exp3b.py`, `exp6.py` – `main.py` finds them automatically |
| `combine_data.py` | merges all raw CSVs → `analysis/all_trials.csv` + `analysis/participant_summary.csv` |

## Data
Each experiment of each session writes its own CSV in `data/`, trial by trial:
`exp4_P12_20261205-173443.csv`. **One row = one trial**, and every file has the same base columns,
so files can be stacked: `experiment` (exp4/exp5/...), `participant_id`, `session_id`,
`trial_index`, `trial_type`, `stimulus`, `response`, `correct`, `rt_ms`, `timestamp`, `dev_mode`,
`simulated`, `timing_scale`, plus go/no-go columns: `is_target`, `outcome`
(hit / miss / false_alarm / correct_rejection), `feedback`, `prev_trial_type`, `target_shape`,
`stim_shape`, `family`, `condition` (+ `pair_fits`, `assignment_method` in Exp. 5).

**End screen** (mouse click or keys 1/2/3): (1) one CSV with all experiments of the session
(`experiment` column), (2) one CSV per experiment, (3) quit. Files go to `~/Desktop/experiment_exports`
(or `./exports`; change `EXPORT_DIR` in `config.py`). Raw data are always already in `data/`.

For analysis: run `python combine_data.py`, then filter `all_trials.csv` on `experiment`.
Main effect = false-alarm rate `potential` vs `no_potential` (`participant_summary.csv`).
Test runs (`--dev/--fast/--simulate`) are excluded unless you pass `--include-test`.

## Choices not specified in the paper (check/adjust)
* The original images are not available: tetromino positions and the six circle **cut profiles** are our
  reconstruction (`python stimuli_factory.py` writes all images + `stimuli_cache/contact_sheet.png`).
* Floating piece / right half is displaced by exactly 1 cell. No-potential = cyclic shuffle of pieces between families.
* Exp. 4: 6 pairs x 4 reps, 12 half-circles x 2 reps. Exp. 5: 4+4 families; 24 bottom-only + 24 piece fillers (config.py).
* Exp. 5 assignment is balanced by participant number instead of fully random.
* Same constraint as Exp. 1: half of the targets directly follow a potential trial, half a no-potential trial.
* RTs are polled at ~1 ms from stimulus onset (fine for this study, not a hardware-timing tool). The paper's
  exclusion rule is implemented as `exclude_acc_le_75` (flag only, nothing is deleted).
