"""
Go/No-Go engine shared by Experiments 1-5 (Guan & Firestone, 2020).

Task: a continuous stream of images; press SPACE whenever the TARGET (a complete
shape) appears, never otherwise. Each image stays 600 ms, then a 1,200 ms blank
frame; responses are accepted during the whole 1,800 ms. The border of the frame
flashes green (correct detection) or red (false alarm) for 200 ms.
"""
import random

from expyriment import stimuli
from expyriment.misc import constants as K

import common
import tetris.scripts.experiment_config as C

# columns that every go/no-go experiment adds to the CSV
GONOGO_COLUMNS = [
    "is_target", "outcome", "feedback", "prev_trial_type",
    "target_shape", "stim_shape", "family", "condition",
]


# ---------------------------------------------------------------- sequencing
def build_stream(rng, targets, potentials, nopotentials, fillers):
    """Randomised trial list with the paper's constraint: half of the target
    trials are DIRECTLY preceded by a potential trial, the other half by a
    no-potential trial. (Each target is glued to its predecessor, then the
    units are shuffled.)"""
    assert len(targets) % 2 == 0
    half = len(targets) // 2
    pot, nopot = list(potentials), list(nopotentials)
    rng.shuffle(pot)
    rng.shuffle(nopot)
    units = [(pot.pop(), t) for t in targets[:half]]
    units += [(nopot.pop(), t) for t in targets[half:]]
    units += [(x,) for x in pot + nopot + list(fillers)]
    rng.shuffle(units)
    seq = [t for u in units for t in u]
    for i, t in enumerate(seq):
        t["prev_trial_type"] = seq[i - 1]["trial_type"] if i else ""
    return seq


def expand(items, reps):
    """[a, b] x reps -> [a, b, a, b, ...] (fresh dict per trial)."""
    return [dict(it) for _ in range(reps) for it in items]


# ----------------------------------------------------------------- simulation
class SimulatedResponder:
    """Fake participant for --simulate: lets you test the whole pipeline."""

    P_PRESS = {"target": 0.97, "potential": 0.03, "no_potential": 0.012}

    def __init__(self, seed=0):
        self.rng = random.Random(seed)
        self._trial, self._rt = None, None

    def poll(self, trial, now_ms, scale):
        if trial is not self._trial:
            self._trial = trial
            p = self.P_PRESS.get(trial["trial_type"], 0.01)
            self._rt = max(250, self.rng.gauss(450, 60)) * scale if self.rng.random() < p else None
        return self._rt is not None and now_ms >= self._rt


# ------------------------------------------------------------------ the task
class _Pics:
    def __init__(self, lib):
        self.lib, self.cache = lib, {}

    def get(self, key, variant):
        k = (key, variant)
        if k not in self.cache:
            p = stimuli.Picture(self.lib.path(key, variant))
            p.preload()
            self.cache[k] = p
        return self.cache[k]


def run_stream(exp, session, logger, trials, lib, extra=None):
    """Run `trials` (list of dicts with keys: key, trial_type, is_target, + any
    extra columns). Returns the list of logged rows."""
    sc = session.timing_scale
    stim_ms, window_ms, fb_ms = (int(C.STIM_MS * sc), int(C.RESPONSE_WINDOW_MS * sc),
                                 max(20, int(C.FEEDBACK_MS * sc)))
    pics = _Pics(lib)
    blank_key = lib.blank()
    for t in trials:                                   # preload everything up front
        for v in ("neutral", "hit", "fa"):
            pics.get(t["key"], v)
    for v in ("neutral", "hit", "fa"):
        pics.get(blank_key, v)

    exp.screen.clear()
    kb = exp.keyboard
    rows = []
    for i, tr in enumerate(trials, start=1):
        kb.clear()
        phase, variant, resp_t, fb_end = "stim", "neutral", None, None

        def show():
            (pics.get(tr["key"], variant) if phase == "stim" else pics.get(blank_key, variant)).present()

        show()
        t0 = exp.clock.time
        while True:
            now = exp.clock.time - t0
            if now >= window_ms:
                break
            if phase == "stim" and now >= stim_ms:
                phase = "blank"
                show()
            if fb_end is not None and now >= fb_end:
                variant, fb_end = "neutral", None
                show()
            if resp_t is None:
                if session.responder is not None:
                    pressed = session.responder.poll(tr, now, sc)
                else:
                    pressed = kb.check([K.K_SPACE]) is not None
                if pressed:
                    resp_t = now
                    feedback = "hit" if tr["is_target"] else "fa"
                    variant, fb_end = feedback, now + fb_ms
                    show()
            exp.clock.wait(1)

        responded = resp_t is not None
        outcome = {(True, True): "hit", (True, False): "miss",
                   (False, True): "false_alarm", (False, False): "correct_rejection"
                   }[(bool(tr["is_target"]), responded)]
        row = {k: v for k, v in tr.items() if k != "key"}
        row.update(
            trial_index=i, stimulus=tr["key"], is_target=int(bool(tr["is_target"])),
            response="space" if responded else "", outcome=outcome,
            correct=int(outcome in ("hit", "correct_rejection")),
            rt_ms=round(resp_t, 1) if responded else "",
            feedback={"hit": "green", "false_alarm": "red"}.get(outcome, "none"),
            **(extra or {}))
        logger.log(**row)
        rows.append(row)
    pics.get(blank_key, "neutral").present()
    return rows


# --------------------------------------------------------------- instructions
def show_instructions(exp, target_word, target_key, other_items, lib):
    """Text page + one preview page per image type (as in the paper: every trial
    type is shown with an explicit 'press' / 'do NOT press' instruction)."""
    common.show_text(exp,
        f"In this task you will see a continuous stream of images, one at a time.\n\n"
        f"Your job: press the SPACEBAR as fast as you can whenever you see a\n"
        f"COMPLETE {target_word.upper()}. Never press for any other image.\n\n"
        f"The images are brief, so stay alert. The frame around the image flashes\n"
        f"GREEN when you correctly detect the {target_word}, and RED when you press by mistake.\n\n"
        f"First, a preview of the images you will see.")
    common.show_image_page(exp, lib.path(target_key), "Press the SPACEBAR!", (120, 230, 120))
    for key, label in other_items:
        common.show_image_page(exp, lib.path(key), "DO NOT press the spacebar!", (240, 110, 110))
    common.show_text(exp, "Ready?\n\nThe task starts when you press SPACE.\n"
                          "Keep one finger on the spacebar.", footer="Press SPACE to start")