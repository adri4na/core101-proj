"""
Experiment 1 - Guan & Firestone (2020): square puzzle pieces.

Target  : a complete square.
Distractors (96 trials in total):
  24 target | 24 potential (two pieces that CAN rebuild the square)
  24 no potential (two pieces that CANNOT)
  24 bottom-only (the remaining bottom part without the floating piece)

Run alone:   python exp1.py [--dev] [--participant 01]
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

from generate_stimuli import StimulusLibrary, SQUARE_FAMILIES, partner


EXPERIMENT_ID = "exp1"
TITLE = "Experiment 1 - squares"
EXTRA_COLUMNS = gonogo.GONOGO_COLUMNS


def build_trials(lib, rng):
    fams = SQUARE_FAMILIES

    base = dict(
        is_target=0,
        target_shape="square",
        stim_shape="square",
    )

    def item(key, ttype, fam="", is_target=0):
        return dict(
            base,
            key=key,
            trial_type=ttype,
            condition=ttype,
            family=fam,
            is_target=is_target,
        )

    # Complete square: target
    target = item(
        lib.square_target(),
        "target",
        is_target=1,
    )

    # Two pieces that can combine to form the square
    potential = [
        item(lib.square_potential(f), "potential", f)
        for f in fams
    ]

    # Two pieces that cannot combine to form the square
    nopotential = [
        item(
            lib.square_nopotential(f, partner(fams, f)),
            "no_potential",
            f,
        )
        for f in fams
    ]

    # Bottom-only stimuli: bottom part without the floating piece
    bottom_only = [
        item(lib.square_bottom_only(f), "bottom_only", f)
        for f in fams
    ]

    return gonogo.build_stream(
        rng,
        targets=gonogo.expand(
            [target],
            C.EXP1_3_N_TARGET,
        ),
        potentials=gonogo.expand(
            potential,
            C.EXP1_3_REPS_PER_PAIR,
        ),
        nopotentials=gonogo.expand(
            nopotential,
            C.EXP1_3_REPS_PER_PAIR,
        ),
        fillers=gonogo.expand(
            bottom_only,
            C.EXP1_3_REPS_PER_BOTTOM,
        ),
    )


def run(exp, session):
    lib = StimulusLibrary()

    rng = random.Random(
        f"{session.participant_id}-{session.session_id}-{EXPERIMENT_ID}"
    )

    trials = build_trials(lib, rng)

    logger = session.logger(EXPERIMENT_ID, EXTRA_COLUMNS)

    try:
        if not session.simulate:
            f = SQUARE_FAMILIES

            gonogo.show_instructions(
                exp,
                "square",
                lib.square_target(),
                [
                    (
                        lib.square_potential(f[2]),
                        "pair",
                    ),
                    (
                        lib.square_nopotential(
                            f[0],
                            partner(f, f[0]),
                        ),
                        "pair",
                    ),
                    (
                        lib.square_bottom_only(f[1]),
                        "bottom_only",
                    ),
                ],
                lib,
            )

        gonogo.run_stream(
            exp,
            session,
            logger,
            trials,
            lib,
        )

    finally:
        logger.close()


if __name__ == "__main__":
    common.run_standalone(sys.modules[__name__])