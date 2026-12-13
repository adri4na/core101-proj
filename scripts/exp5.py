"""
Experiment 5 - Guan & Firestone (2020): isolating "possibility" from geometric fit.

Every participant sees the SAME distractors (potential-square pairs, potential-circle
pairs, blocks with a hole, half circles). Only the TARGET differs:
  * square-target group: potential squares = 'potential', potential circles = 'no_potential'
  * circle-target group: the reverse.
So 'geometric compatibility' is identical in both conditions; only "could these
pieces create MY target?" differs.

120 trials: 24 target | 24 potential | 24 no potential | 24 bottom-only | 24 piece.
(The paper does not give the exact filler counts; the split above is our choice,
editable in config.py.)

Target assignment (--target auto|square|circle): 'auto' balances by participant
number (odd -> square, even -> circle); non-numeric ids are assigned at random.
"""
import random
import re
import sys

import common
import tetris.scripts.experiment_config as C
import tetris.scripts.gonogo as gonogo

from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
STIMULI_DIR = PROJECT_ROOT / "stimuli"

sys.path.insert(0, str(STIMULI_DIR))

from generate_stimuli import StimulusLibrary, partner

EXPERIMENT_ID = "exp5"
TITLE = "Experiment 5 - isolating possibility"
EXTRA_COLUMNS = gonogo.GONOGO_COLUMNS + ["pair_fits", "assignment_method"]


def assign_target(session, rng):
    arg = getattr(session, "target_arg", "auto")
    if arg in ("square", "circle"):
        return arg, "manual"
    digits = re.sub(r"\D", "", session.participant_id)
    if digits:
        return ("circle" if int(digits) % 2 == 0 else "square"), "parity"
    return rng.choice(["square", "circle"]), "random"


def build_trials(lib, rng, target_shape, method):
    sq, ci = C.EXP5_SQUARE_FAMILIES, C.EXP5_CIRCLE_FAMILIES

    def item(key, ttype, stim_shape, fam, fits=0, is_target=0):
        return dict(key=key, trial_type=ttype, condition=ttype, is_target=is_target,
                    target_shape=target_shape, stim_shape=stim_shape, family=fam,
                    pair_fits=fits, assignment_method=method)

    sq_pairs = [item(lib.square_potential(f), "", "square", f, 1) for f in sq]
    ci_pairs = [item(lib.circle_potential(f), "", "circle", f, 1) for f in ci]
    mine, other = (sq_pairs, ci_pairs) if target_shape == "square" else (ci_pairs, sq_pairs)
    potential = [dict(x, trial_type="potential", condition="potential") for x in mine]
    nopotential = [dict(x, trial_type="no_potential", condition="no_potential") for x in other]

    bottoms = [item(lib.square_bottom_only(f), "bottom_only", "square", f) for f in sq]
    pieces = [item(lib.circle_piece(s, f), "piece", "circle", f) for f in ci for s in "LR"]
    tkey = lib.square_target() if target_shape == "square" else lib.circle_target()
    target = item(tkey, "target", target_shape, "", 0, is_target=1)

    return gonogo.build_stream(
        rng,
        targets=gonogo.expand([target], C.EXP5_N_TARGET),
        potentials=gonogo.expand(potential, C.EXP5_REPS_POTENTIAL),
        nopotentials=gonogo.expand(nopotential, C.EXP5_REPS_NO_POTENTIAL),
        fillers=gonogo.expand(bottoms, C.EXP5_REPS_BOTTOM_ONLY) + gonogo.expand(pieces, C.EXP5_REPS_PIECE),
    ), potential, nopotential


def run(exp, session):
    lib = StimulusLibrary()
    rng = random.Random(f"{session.participant_id}-{session.session_id}-{EXPERIMENT_ID}")
    target_shape, method = assign_target(session, rng)
    trials, potential, nopotential = build_trials(lib, rng, target_shape, method)
    logger = session.logger(EXPERIMENT_ID, EXTRA_COLUMNS)
    try:
        if not session.simulate:
            tkey = lib.square_target() if target_shape == "square" else lib.circle_target()
            others = [(potential[0]["key"], "pair"), (nopotential[0]["key"], "pair"),
                      (lib.square_bottom_only(C.EXP5_SQUARE_FAMILIES[0]), "block"),
                      (lib.circle_piece("L", C.EXP5_CIRCLE_FAMILIES[0]), "piece")]
            gonogo.show_instructions(exp, target_shape, tkey, others, lib)
        gonogo.run_stream(exp, session, logger, trials, lib)
    finally:
        logger.close()


if __name__ == "__main__":
    common.run_standalone(sys.modules[__name__])