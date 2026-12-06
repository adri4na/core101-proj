# Guan & Firestone (2020) – replication (Expyriment)

Experiments 4 and 5 are Go/No-Go. 
Experiment 6 is a colour task.

## Install & run
```
pip install -r requirements.txt
python stimuli_factory.py      # write stimuli_cache/ (do this before Experiment 6)
python exp4.py                 # Experiment 4 alone
python exp5.py                 # Experiment 5 alone
python exp6.py 
python main.py                 # ALL experiments found in the folder, one session
python main.py --experiments exp4 exp5 --shuffle
```
Useful flags: `--participant 123`, `--dev` (800×600 window),
`--no-opengl` (if the window fails to open),
`--simulate --fast` (fake participant, 10× faster; flagged in the CSV, not for real data),
`--target square|circle` (Exp. 5; default = odd participant number → square, even → circle).

ESC opens Expyriment's quit menu.


## Files
| file | role |
|---|---|
| `config.py` | timings (600 ms / 1200 ms / 200 ms feedback), sizes, trial counts, folders, Exp. 6 match types |
| `stimuli_factory.py` | draws every stimulus (squares + tetrominoes, circle halves), including the coloured Exp. 6 set |
| `gonogo.py` | Go/No-Go engine for Experiments 4 and 5 |
| `common.py` | session, CSV logger, end screen with save buttons, launcher |
| `exp4.py`, `exp5.py` | Go/No-Go (96 and 120 trials) |
| `exp6.py` | colour task (128 trials) |
| `exp_template.py` | copy to `exp1.py`, `exp2.py`, `exp3a.py`, `exp3b.py` – `main.py` finds them automatically |
| `combine_data.py` | reads `data/` and writes `analysis/` (does not modify the raw files) |

## Data
Each experiment of each session writes its own CSV in `data/`, trial by trial:
`exp4_P12_20261205-173443.csv`. **One row = one trial**, and every file has the same base columns,
so files can be stacked: `experiment` (exp4/exp5/...), `participant_id`, `session_id`,
`trial_index`, `trial_type`, `stimulus`, `response`, `correct`, `rt_ms`, `timestamp`, `dev_mode`,
`simulated`, `timing_scale`.

Experiments 4 and 5 add `is_target`, `outcome`
(hit / miss / false_alarm / correct_rejection), `feedback`, `prev_trial_type`, `target_shape`,
`stim_shape`, `family`, `condition` (+ `pair_fits`, `assignment_method` in Exp. 5).

Experiment 6 adds `prime_or_target`, `stim_shape`, `color`, `family`, `match_id`,
`prev_shape`, `prev_color`, `condition`, `color_match`.
`condition` is `potential` or `no_potential` on target rows and blank on primes.
`color_match` is separate from `condition`.

**End screen** (mouse click or keys 1/2/3): (1) one CSV with all experiments of the session
(`experiment` column), (2) one CSV per experiment, (3) quit. Files go to `~/Desktop/experiment_exports`
(or `./exports`; change `EXPORT_DIR` in `config.py`). Raw data are always already in `data/`.

## Analysis
```
python combine_data.py                 # real runs only
python combine_data.py --include-test  # also --dev / --fast / --simulate
```
`analysis/all_trials.csv` is every trial. Filter on `experiment`.

For Experiments 4 and 5, `analysis/participant_summary.csv` has the false-alarm rate
`potential` vs `no_potential`.

For Experiment 6, only a session with all 128 trials is summarised. Shorter files stay in
`all_trials.csv` and are left out of the summary. `analysis/exp6_summary.csv` has, for
target trials, `n`, accuracy, and mean RT on correct colour responses.
`analysis/exp6_rt.png` is the bar chart of that mean RT, potential vs no potential.
Colour match and mismatch are collapsed, as in the paper.
