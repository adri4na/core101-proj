"""
Experiment 4 - Guan & Firestone (2020): generalisation to circular "puzzle pieces".

Target  : a complete circle.
Distractors (96 trials in total):
  24 target | 24 potential (two halves that CAN rebuild the circle)
  24 no potential (two halves that CANNOT) | 24 piece (a single half only)

Run alone:   python exp4.py [--dev] [--participant 01]
Or from main.py together with the other experiments.
"""

import random
import sys

import common
import tetris.scripts.experiment_config as C
import tetris.scripts.gonogo as gonogo

from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
STIMULI_DIR = PROJECT_ROOT / "stimuli"

sys.path.insert(0, str(STIMULI_DIR))

from generate_stimuli import StimulusLibrary, CIRCLE_FAMILIES, partner

EXPERIMENT_ID = "exp4"
TITLE = "Experiment 4 - circles"
EXTRA_COLUMNS = gonogo.GONOGO_COLUMNS


def build_trials(lib, rng):
    fams = CIRCLE_FAMILIES
    base = dict(is_target=0, target_shape="circle", stim_shape="circle")

    def item(key, ttype, fam="", is_target=0):
        return dict(base, key=key, trial_type=ttype, condition=ttype, family=fam, is_target=is_target)

    target = item(lib.circle_target(), "target", is_target=1)
    potential = [item(lib.circle_potential(f), "potential", f) for f in fams]
    nopotential = [item(lib.circle_nopotential(f, partner(fams, f)), "no_potential", f) for f in fams]
    pieces = [item(lib.circle_piece(side, f), "piece", f) for f in fams for side in "LR"]

    return gonogo.build_stream(
        rng,
        targets=gonogo.expand([target], C.EXP4_N_TARGET),
        potentials=gonogo.expand(potential, C.EXP4_REPS_PER_PAIR),
        nopotentials=gonogo.expand(nopotential, C.EXP4_REPS_PER_PAIR),
        fillers=gonogo.expand(pieces, C.EXP4_REPS_PER_PIECE),
    )


def run(exp, session):
    lib = StimulusLibrary()
    rng = random.Random(f"{session.participant_id}-{session.session_id}-{EXPERIMENT_ID}")
    trials = build_trials(lib, rng)
    logger = session.logger(EXPERIMENT_ID, EXTRA_COLUMNS)
    try:
        if not session.simulate:
            f = CIRCLE_FAMILIES
            gonogo.show_instructions(
                exp, "circle", lib.circle_target(),
                [(lib.circle_potential(f[2]), "pair"),
                 (lib.circle_nopotential(f[0], partner(f, f[0])), "pair"),
                 (lib.circle_piece("L", f[1]), "piece")], lib)
        gonogo.run_stream(exp, session, logger, trials, lib)
    finally:
        logger.close()


if __name__ == "__main__":
    common.run_standalone(sys.modules[__name__])