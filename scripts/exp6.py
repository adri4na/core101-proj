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
from functools import lru_cache
from pathlib import Path

from expyriment import misc, stimuli
from expyriment.misc import constants as K

import common
import tetris.scripts.experiment_config as C

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STIMULI_DIR = PROJECT_ROOT / "stimuli"

sys.path.insert(0, str(STIMULI_DIR))

from generate_stimuli import COLOUR_RGB, StimulusLibrary

EXPERIMENT_ID = "exp6"
TITLE = "Experiment 6 - colour"
EXTRA_COLUMNS = [
    "prime_or_target", "stim_shape", "color", "family", "match_id",
    "prev_shape", "prev_color", "condition", "color_match",
]
SHAPES = ("circle", "square")
COLOURS = ("blue", "yellow")
SIM_RT_MS = 450
PRACTICE_N = 5

INK = (235, 235, 235)
MUTED = (160, 160, 160)
RULE = (95, 95, 95)
BLUE = COLOUR_RGB["blue"]
YELLOW = COLOUR_RGB["yellow"]
GREEN = C.HIT_COLOUR
RED = C.FA_COLOUR
PAGE_W = 640          # text column width, in dev-window pixels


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
    """600 ms image, 1200 ms blank. B or Y accepted for the whole 1800 ms.

    Pass logger=None to run without writing rows (used for practice).
    """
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

        if logger is not None:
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


def _practice_trials(trials, rng):
    """Five short practice items drawn from the full set (order independent)."""
    pool = list(trials)
    rng.shuffle(pool)
    return pool[:PRACTICE_N]


# ---------------------------------------------------------- instruction pages
@lru_cache(maxsize=1)
def _font():
    for name in ("Avenir Next", "Helvetica Neue", "FreeSans"):
        path = misc.find_font(name)
        if path:
            return path
    return None


def _text(exp, text, size, colour=INK, bold=False):
    return stimuli.TextLine(text, text_font=_font(), text_size=common.spx(exp, size),
                            text_colour=colour, text_bold=bold)


def _keycap(exp, label, fill, ink=(25, 25, 25), size=19):
    """Keyboard-key badge: rounded filled box with the key name."""
    letter = _text(exp, label, size, ink, bold=True)
    tw, th = letter.surface_size
    h = th + common.spx(exp, 8)
    w = max(h, tw + common.spx(exp, 18))
    badge = stimuli.Canvas((w, h), colour=C.BG_COLOUR)
    stimuli.Rectangle((w, h), colour=fill, corner_rounding=common.spx(exp, 6)).plot(badge)
    letter.plot(badge)
    return badge


def _row(screen, exp, y, parts, indent=0):
    """Plot parts left to right from the left edge of the text column.
    An int in parts is a horizontal gap in dev-window pixels."""
    x = -common.spx(exp, PAGE_W) // 2 + common.spx(exp, indent)
    y = common.spx(exp, y)
    for part in parts:
        if isinstance(part, int):
            x += common.spx(exp, part)
            continue
        w = part.surface_size[0]
        part.position = (x + w // 2, y)
        part.plot(screen)
        x += w


def _rule(screen, exp, y):
    stimuli.Rectangle((common.spx(exp, PAGE_W), max(1, common.spx(exp, 2))), colour=RULE,
                      position=(0, common.spx(exp, y))).plot(screen)


def _header(screen, exp, title):
    _row(screen, exp, 250, [_text(exp, "EXPERIMENT 6", 15, MUTED, bold=True)])
    _row(screen, exp, 218, [_text(exp, title, 34, INK, bold=True)])
    _rule(screen, exp, 190)


def _footer(screen, exp, text):
    _rule(screen, exp, -238)
    _row(screen, exp, -262, [_text(exp, text, 15, MUTED)])


def _bullet(exp, *parts, size=20):
    return [_text(exp, "•", size, MUTED), 14,
            *(_text(exp, p, size) if isinstance(p, str) else p for p in parts)]


def _welcome_page(exp, practised=False):
    """Returns True for practice (SPACE), False to go on to the experiment (S)."""
    t = lambda s, colour=INK, bold=False: _text(exp, s, 20, colour, bold)
    scr = stimuli.BlankScreen()
    _header(scr, exp, "Colour Task")
    _row(scr, exp, 160, [_text(exp, "Welcome, and thank you for taking part.", 20, MUTED)])

    _row(scr, exp, 118, _bullet(exp, "You will see blocky shapes, one at a time."))
    _row(scr, exp, 80, _bullet(exp, "Press", 8, _keycap(exp, "B", BLUE), 8,
                               "if the shape is ", t("BLUE", BLUE, True), "."))
    _row(scr, exp, 42, _bullet(exp, "Press", 8, _keycap(exp, "Y", YELLOW), 8,
                               "if the shape is ", t("YELLOW", YELLOW, True), "."))
    _row(scr, exp, 4, _bullet(exp, "Images are brief, so please respond quickly and accurately."))
    _row(scr, exp, -34, _bullet(exp, "The frame turns ", t("green", GREEN, True),
                                " when correct and ", t("red", RED, True), " when incorrect."))
    _rule(scr, exp, -66)

    if practised:
        question = "Would you like to practise once more?"
        space_row = [t(f"Redo practice ({PRACTICE_N} trials)")]
        s_label = "Continue to the experiment"
    else:
        question = "First time? We recommend a short practice."
        space_row = [t(f"Begin practice ({PRACTICE_N} trials)"),
                     _text(exp, "   recommended", 17, MUTED)]
        s_label = "Skip practice and continue to the experiment"
    _row(scr, exp, -98, [_text(exp, question, 20, INK, True)])
    _row(scr, exp, -140, [_keycap(exp, "SPACE", INK), 16, *space_row])
    _row(scr, exp, -182, [_keycap(exp, "S", INK), 16, t(s_label)])
    _footer(scr, exp, "Practice trials are not recorded.")
    scr.present()

    exp.keyboard.clear()
    key, _ = exp.keyboard.wait(keys=[K.K_SPACE, K.K_s])
    return key == K.K_SPACE


def _ready_page(exp, n_trials, practised):
    t = lambda s, colour=INK, bold=False: _text(exp, s, 20, colour, bold)
    scr = stimuli.BlankScreen()
    _header(scr, exp, "Practice complete" if practised else "Ready to begin")
    _row(scr, exp, 140, [t("Thank you. The experiment will begin next.")])
    _row(scr, exp, 90, _bullet(exp, f"There are {n_trials} trials, about four minutes."))
    _row(scr, exp, 52, _bullet(exp, "Keep one finger on", 8, _keycap(exp, "B", BLUE), 8,
                               "and one on", 8, _keycap(exp, "Y", YELLOW), "."))
    _row(scr, exp, 14, _bullet(exp, "Please respond as quickly and accurately as you can."))
    _rule(scr, exp, -66)
    _row(scr, exp, -110, [_keycap(exp, "SPACE", INK), 16, t("Start the experiment")])
    _footer(scr, exp, "From here on, every response is recorded.")
    scr.present()

    exp.keyboard.clear()
    exp.keyboard.wait(keys=[K.K_SPACE])


def run(exp, session):
    rng = random.Random(f"{session.participant_id}-{session.session_id}-{EXPERIMENT_ID}")
    trials = build_trials(rng)
    print_counts(trials)
    lib = StimulusLibrary()
    _require_cached(lib, trials)
    logger = session.logger(EXPERIMENT_ID, EXTRA_COLUMNS)
    try:
        if not session.simulate:
            practice_rng = random.Random(
                f"{session.participant_id}-{session.session_id}-{EXPERIMENT_ID}-practice")
            practised = False
            while _welcome_page(exp, practised):
                _run_colour(exp, session, None, lib, _practice_trials(trials, practice_rng))
                practised = True
            _ready_page(exp, len(trials), practised)
        _run_colour(exp, session, logger, lib, trials)
    finally:
        logger.close()


if __name__ == "__main__":
    common.run_standalone(sys.modules[__name__])
