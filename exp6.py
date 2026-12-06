"""
Experiment 6 — colour judgement (Guan & Firestone, 2020).

128 trials: 64 prime-then-target pairs. A prime is a matching piece-pair.
A target is a complete square or circle. Potential means the prime can build
that target; no potential means it is the other shape. The task is only the
colour: B for blue, Y for yellow.

Images come from stimuli_cache/. Rebuild them with: python stimuli_factory.py

    python exp6.py --dev --participant 777
"""
import random
import sys
from pathlib import Path

from expyriment import stimuli
from expyriment.misc import constants as K

import common
import config as C
from stimuli_factory import StimulusLibrary

EXPERIMENT_ID = "exp6"
TITLE = "Experiment 6 - colour"
EXTRA_COLUMNS = [
    "prime_or_target", "stim_shape", "color", "family", "match_id",
    "prev_shape", "prev_color", "condition", "color_match",
]
SHAPES = ("circle", "square")
COLOURS = ("blue", "yellow")
SIM_RT_MS = 450


def _key(shape, colour, family=None):
    if family is None:
        prefix = "sq" if shape == "square" else "ci"
        return f"{prefix}_target_{colour}"
    prefix = "sq_pot" if shape == "square" else "ci_pot"
    return f"{prefix}_{family}_{colour}"


def build_trials(rng):
    """64 shuffled pairs, each prime then its target. Same loops as the original script."""
    pairs = []
    for prime_shape in SHAPES:
        families = C.EXP6_CIRCLE_MATCHES if prime_shape == "circle" else C.EXP6_SQUARE_MATCHES
        for target_shape in SHAPES:
            for prime_colour in COLOURS:
                for target_colour in COLOURS:
                    for match_id, family in enumerate(families, start=1):
                        prime = dict(
                            key=_key(prime_shape, prime_colour, family),
                            prime_or_target="prime", stim_shape=prime_shape,
                            color=prime_colour, family=family, match_id=match_id,
                        )
                        target = dict(
                            key=_key(target_shape, target_colour),
                            prime_or_target="target", stim_shape=target_shape,
                            color=target_colour, family="", match_id=0,
                        )
                        pairs.append((prime, target))
    rng.shuffle(pairs)
    trials = [trial for pair in pairs for trial in pair]
    previous = None
    for trial in trials:
        trial["prev_shape"] = "" if previous is None else previous["stim_shape"]
        trial["prev_color"] = "" if previous is None else previous["color"]
        if trial["prime_or_target"] == "target":
            same = trial["prev_shape"] == trial["stim_shape"]
            trial["condition"] = "potential" if same else "no_potential"
        else:
            trial["condition"] = ""
        trial["color_match"] = "" if previous is None else int(trial["color"] == previous["color"])
        trial["trial_type"] = trial["condition"] or "prime"
        previous = trial
    return trials


def print_counts(trials):
    targets = [t for t in trials if t["prime_or_target"] == "target"]
    rows = [
        ("trials", len(trials)),
        ("primes", sum(t["prime_or_target"] == "prime" for t in trials)),
        ("targets", len(targets)),
        ("potential", sum(t["condition"] == "potential" for t in targets)),
        ("no_potential", sum(t["condition"] == "no_potential" for t in targets)),
        ("blue", sum(t["color"] == "blue" for t in trials)),
        ("yellow", sum(t["color"] == "yellow" for t in trials)),
    ]
    print("Exp. 6 trial counts")
    for name, n in rows:
        print(f"  {name:12} {n}")


def _require_cached(lib, trials):
    missing = []
    for trial in trials:
        path = Path(lib.path(trial["key"]))
        if not path.exists():
            missing.append(path.name)
    if missing:
        sample = ", ".join(missing[:4])
        raise FileNotFoundError(
            f"Missing {len(missing)} stimulus file(s) ({sample}). "
            "Run: python stimuli_factory.py")


def _preload(lib, trials, scale):
    cache = {}
    keys = {t["key"] for t in trials}
    keys.add(lib.blank())
    for key in keys:
        for variant in ("neutral", "hit", "fa"):
            picture = stimuli.Picture(lib.path(key, variant))
            if scale > 1:
                picture.scale(scale)
            picture.preload()
            cache[(key, variant)] = picture
    return cache


def _progress(picture, trial_index, n_trials, scale):
    """Bar just above the image. Fills with the trial now on screen."""
    bar_w, bar_h = int(round(160 * scale)), max(12, int(round(12 * scale)))
    bar_y = picture.surface_size[1] // 2 + int(round(28 * scale))
    fill_w = max(2, int(round(bar_w * trial_index / n_trials)))
    label = stimuli.TextLine(
        "Progress", position=(0, bar_y + int(round(20 * scale))),
        text_size=max(16, int(round(16 * scale))), text_colour=(210, 210, 210),
    )
    track = stimuli.Rectangle((bar_w, bar_h), colour=(225, 225, 225), position=(0, bar_y))
    fill = stimuli.Rectangle(
        (fill_w, bar_h), colour=(120, 120, 120),
        position=(int(round(-bar_w / 2 + fill_w / 2)), bar_y),
    )
    return label, track, fill


def _present(picture, progress):
    screen = stimuli.BlankScreen()
    picture.plot(screen)
    for item in progress:
        item.plot(screen)
    screen.present()


def _run_colour(exp, session, logger, lib, trials):
    """600 ms image, 1200 ms blank. B or Y accepted for the whole 1800 ms."""
    scale = session.timing_scale
    stim_ms = int(C.STIM_MS * scale)
    window_ms = int(C.RESPONSE_WINDOW_MS * scale)
    feedback_ms = max(20, int(C.FEEDBACK_MS * scale))
    sim_rt = SIM_RT_MS * scale
    view = session.display_scale
    pics = _preload(lib, trials, view)
    blank = lib.blank()
    keys = {K.K_b: "b", K.K_y: "y"}
    n_trials = len(trials)

    exp.screen.clear()
    keyboard = exp.keyboard
    for i, trial in enumerate(trials, start=1):
        keyboard.clear()
        phase, variant, response, rt = "stim", "neutral", "", None
        feedback_until = None
        correct_key = "b" if trial["color"] == "blue" else "y"
        progress = _progress(pics[(blank, "neutral")], i, n_trials, view)

        def show(key=trial["key"]):
            which = key if phase == "stim" else blank
            _present(pics[(which, variant)], progress)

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
                pressed = correct_key if session.simulate and now >= sim_rt else None
                if pressed is None and not session.simulate:
                    hit = keyboard.check(list(keys))
                    pressed = keys.get(hit)
                if pressed is not None:
                    response, rt = pressed, now
                    variant = "hit" if pressed == correct_key else "fa"
                    feedback_until = now + feedback_ms
                    show()
            exp.clock.wait(1)

        logger.log(
            trial_index=i,
            trial_type=trial["trial_type"],
            stimulus=trial["key"],
            response=response,
            correct=int(response == correct_key),
            rt_ms=round(rt, 1) if rt is not None else "",
            prime_or_target=trial["prime_or_target"],
            stim_shape=trial["stim_shape"],
            color=trial["color"],
            family=trial["family"],
            match_id=trial["match_id"],
            prev_shape=trial["prev_shape"],
            prev_color=trial["prev_color"],
            condition=trial["condition"],
            color_match=trial["color_match"],
        )
    pics[(blank, "neutral")].present()


def run(exp, session):
    rng = random.Random(f"{session.participant_id}-{session.session_id}-{EXPERIMENT_ID}")
    trials = build_trials(rng)
    print_counts(trials)
    lib = StimulusLibrary()
    _require_cached(lib, trials)
    logger = session.logger(EXPERIMENT_ID, EXTRA_COLUMNS)
    try:
        if not session.simulate:
            common.show_text(
                exp,
                "You will see blocky shapes, one at a time.\n\n"
                "Press B if the shape is BLUE.\n"
                "Press Y if the shape is YELLOW.\n\n"
                "Each image is only on screen briefly. The frame turns green\n"
                "when the colour you reported is right, and red when it is wrong.\n\n"
                f"There are {len(trials)} trials.",
            )
        _run_colour(exp, session, logger, lib, trials)
    finally:
        logger.close()


if __name__ == "__main__":
    common.run_standalone(sys.modules[__name__])
