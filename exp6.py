"""
Experiment 6, phase A — colour judgement smoke test.

One complete blue square, repeated a few times. Press B if it is blue and Y if
it is yellow. This is not the 128-trial factorial yet: it checks that a tinted
stimulus appears, B/Y are recorded, and one CSV row is written per trial.

    python exp6.py --dev --participant DEV
"""
import sys

from expyriment import stimuli
from expyriment.misc import constants as K

import common
import config as C
from stimuli_factory import StimulusLibrary

EXPERIMENT_ID = "exp6"
TITLE = "Experiment 6 - colour (phase A)"
EXTRA_COLUMNS = ()

# Same image each time, long enough to try both keys. Replaced in later phases.
N_TRIALS = 4
SHOWN_COLOUR = "blue"
CORRECT_KEY = "b"
SIM_RT_MS = 450


def _pics(lib, key):
    cache = {}
    for stim_key in (key, lib.blank()):
        for variant in ("neutral", "hit", "fa"):
            picture = stimuli.Picture(lib.path(stim_key, variant))
            picture.preload()
            cache[(stim_key, variant)] = picture
    return cache


def _run_colour(exp, session, logger, lib, key):
    """600 ms image, 1200 ms blank. B or Y accepted for the whole 1800 ms."""
    scale = session.timing_scale
    stim_ms = int(C.STIM_MS * scale)
    window_ms = int(C.RESPONSE_WINDOW_MS * scale)
    feedback_ms = max(20, int(C.FEEDBACK_MS * scale))
    sim_rt = SIM_RT_MS * scale
    pics = _pics(lib, key)
    blank = lib.blank()
    keys = {K.K_b: "b", K.K_y: "y"}

    exp.screen.clear()
    keyboard = exp.keyboard
    for i in range(1, N_TRIALS + 1):
        keyboard.clear()
        phase, variant, response, rt = "stim", "neutral", "", None
        feedback_until = None

        def show():
            which = key if phase == "stim" else blank
            pics[(which, variant)].present()

        show()
        t0 = exp.clock.time
        while True:
            now = exp.clock.time - t0
            if now >= window_ms:
                break
            if phase == "stim" and now >= stim_ms:
                phase = "blank"
                show()
            if feedback_until is not None and now >= feedback_until:
                variant, feedback_until = "neutral", None
                show()
            if rt is None:
                pressed = "b" if session.simulate and now >= sim_rt else None
                if pressed is None and not session.simulate:
                    hit = keyboard.check(list(keys))
                    pressed = keys.get(hit)
                if pressed is not None:
                    response, rt = pressed, now
                    variant = "hit" if pressed == CORRECT_KEY else "fa"
                    feedback_until = now + feedback_ms
                    show()
            exp.clock.wait(1)

        logger.log(
            trial_index=i,
            trial_type=SHOWN_COLOUR,
            stimulus=key,
            response=response,
            correct=int(response == CORRECT_KEY),
            rt_ms=round(rt, 1) if rt is not None else "",
        )
    pics[(blank, "neutral")].present()


def run(exp, session):
    lib = StimulusLibrary()
    key = lib.square_target_colour(SHOWN_COLOUR)
    lib.blank()
    logger = session.logger(EXPERIMENT_ID, EXTRA_COLUMNS)
    try:
        if not session.simulate:
            common.show_text(
                exp,
                "You will see a square made of small blocks.\n\n"
                "Press B if the square is BLUE.\n"
                "Press Y if the square is YELLOW.\n\n"
                "The square is only on screen briefly. The frame turns green\n"
                "when the colour you reported is right, and red when it is wrong.\n\n"
                f"There are {N_TRIALS} trials.",
            )
        _run_colour(exp, session, logger, lib, key)
    finally:
        logger.close()


if __name__ == "__main__":
    common.run_standalone(sys.modules[__name__])
