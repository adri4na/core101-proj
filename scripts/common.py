"""
Shared infrastructure: session handling, CSV logging, end screen with save buttons,
and the launcher used by main.py AND by each experiment script when run alone.

CONTRACT for an experiment module (exp1.py ... exp6.py)
-------------------------------------------------------
    EXPERIMENT_ID = "exp4"                 # short id written in the CSV
    TITLE         = "Circles (Exp. 4)"
    EXTRA_COLUMNS = ["is_target", ...]     # experiment-specific CSV columns
    def run(exp, session): ...            # runs the whole experiment, logs trials

and at the bottom:  if __name__ == "__main__": common.run_standalone(sys.modules[__name__])
See exp_template.py.
"""
import argparse
import csv
import importlib
import os
import random
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
STIMULI_DIR = PROJECT_ROOT / "stimuli"

sys.path.insert(0, str(STIMULI_DIR))

import stimuli_config as S

import expyriment
from expyriment import control, design, io, stimuli
from expyriment.misc import constants as K

import tetris.scripts.experiment_config as C

# One row = one trial. These columns exist in EVERY experiment's CSV, so files
# from different experiments can be stacked directly.
BASE_COLUMNS = [
    "experiment", "participant_id", "session_id",
    "trial_index", "trial_type", "stimulus", "response", "correct", "rt_ms",
    "timestamp", "dev_mode", "simulated", "timing_scale",
]


# ------------------------------------------------------------------ session
class Session:
    def __init__(self, participant_id, dev=False, simulate=False, fast=False):
        self.participant_id = str(participant_id)
        self.session_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.dev = dev
        self.simulate = simulate
        self.timing_scale = C.DEV_TIMING_SCALE if fast else 1.0
        self.files = {}              # experiment_id -> csv path
        self.responder = None        # set by --simulate
        C.DATA_DIR.mkdir(parents=True, exist_ok=True)

    def logger(self, experiment_id, extra_columns=()):
        lg = DataLogger(self, experiment_id, extra_columns)
        self.files[experiment_id] = lg.path
        return lg


class DataLogger:
    """Incremental CSV writer (flushed after every trial: a crash loses nothing)."""

    def __init__(self, session, experiment_id, extra_columns=()):
        self.s, self.experiment_id = session, experiment_id
        self.columns = BASE_COLUMNS + [c for c in extra_columns if c not in BASE_COLUMNS]
        name = f"{experiment_id}_P{session.participant_id}_{session.session_id}.csv"
        self.path = C.DATA_DIR / name
        self._f = open(self.path, "w", newline="", encoding="utf-8")
        self._w = csv.DictWriter(self._f, fieldnames=self.columns)
        self._w.writeheader()
        self._f.flush()

    def log(self, **row):
        unknown = set(row) - set(self.columns)
        if unknown:
            raise KeyError(f"Columns not declared in EXTRA_COLUMNS: {sorted(unknown)}")
        row.setdefault("experiment", self.experiment_id)
        row.setdefault("participant_id", self.s.participant_id)
        row.setdefault("session_id", self.s.session_id)
        row.setdefault("timestamp", datetime.now().isoformat(timespec="milliseconds"))
        row.setdefault("dev_mode", int(self.s.dev))
        row.setdefault("simulated", int(self.s.simulate))
        row.setdefault("timing_scale", self.s.timing_scale)
        self._w.writerow(row)
        self._f.flush()

    def close(self):
        if not self._f.closed:
            self._f.close()


def merge_csvs(paths, out_path):
    """Stack CSVs into one (union of columns, missing cells left empty)."""
    rows, cols = [], []
    for p in paths:
        with open(p, newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            for c in r.fieldnames or []:
                if c not in cols:
                    cols.append(c)
            rows.extend(r)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return out_path


# The dev window is 800x600, and the pictures are drawn for that size.
# Fullscreen uses the same proportion, so shapes and text stay readable.
_DEV_WINDOW_H = 600


def display_scale(exp):
    """1 in the dev window. Larger in fullscreen, by the screen height."""
    if exp.screen.window_mode:
        return 1.0
    return exp.screen.size[1] / _DEV_WINDOW_H


def spx(exp, n):
    return int(round(n * display_scale(exp)))


# ------------------------------------------------------------- basic screens
def show_text(exp, text, key=K.K_SPACE, size=None, footer="Press SPACE to continue"):
    w, h = exp.screen.size
    box = stimuli.TextBox(text, size=(min(w - spx(exp, 80), spx(exp, 1000)), h - spx(exp, 160)),
                          position=(0, spx(exp, 10)),
                          text_size=spx(exp, size or C.TEXT_SIZE), text_colour=(230, 230, 230),
                          text_justification=1)
    foot = stimuli.TextLine(footer, position=(0, -(h // 2 - spx(exp, 30))), text_size=spx(exp, 18),
                            text_colour=(150, 150, 150))
    scr = stimuli.BlankScreen()
    box.plot(scr)
    foot.plot(scr)
    scr.present()
    exp.keyboard.clear()
    exp.keyboard.wait(keys=[key])


def show_image_page(exp, image_path, caption, caption_colour=(230, 230, 230)):
    w, h = exp.screen.size
    scr = stimuli.BlankScreen()
    stimuli.Picture(image_path, position=(0, 30)).plot(scr)
    stimuli.TextLine(caption, position=(0, -(h // 2 - spx(exp, 70))), text_size=spx(exp, 26),
                     text_colour=caption_colour).plot(scr)
    stimuli.TextLine("Press SPACE to continue", position=(0, -(h // 2 - spx(exp, 30))),
                     text_size=spx(exp, 16), text_colour=(150, 150, 150)).plot(scr)
    scr.present()
    exp.keyboard.clear()
    exp.keyboard.wait(keys=[K.K_SPACE])


def _ask(exp, message, default=""):
    return io.TextInput(message, position=(0, 0), message_text_size=spx(exp, 26),
                        user_text_size=spx(exp, 26)).get(default).strip()


# --------------------------------------------------------------- end screen
def default_export_dir():
    if C.EXPORT_DIR:
        return Path(C.EXPORT_DIR)
    desktop = Path.home() / "Desktop"
    return desktop / "experiment_exports" if desktop.exists() else C.ROOT / "exports"


def export_session(session, mode):
    """mode 'combined'  -> ONE csv with an `experiment` column (+ one row per trial)
       mode 'separate'  -> one csv per experiment
       Returns list of written paths."""
    out_dir = default_export_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = list(session.files.values())
    stamp = f"P{session.participant_id}_{session.session_id}"
    if mode == "combined":
        return [merge_csvs(paths, out_dir / f"session_{stamp}_ALL.csv")]
    written = []
    for p in paths:
        dst = out_dir / Path(p).name
        shutil.copyfile(p, dst)
        written.append(dst)
    return written


def end_screen(exp, session):
    """Final screen with three clickable buttons (or keys 1 / 2 / 3)."""
    buttons = [
        ("1  Save ONE file (all experiments)", "combined", (0, spx(exp, 60))),
        ("2  Save one file PER experiment", "separate", (0, spx(exp, -20))),
        ("3  Finish and quit", "quit", (0, spx(exp, -100))),
    ]
    size = (spx(exp, 520), spx(exp, 56))
    status = "Your data are already stored in the data/ folder."

    def draw():
        scr = stimuli.BlankScreen()
        stimuli.TextLine(C.ENDSCREEN_TITLE, position=(0, spx(exp, 230)), text_size=spx(exp, 40),
                         text_colour=(230, 230, 230)).plot(scr)
        stimuli.TextLine("This is the end of the session.", position=(0, spx(exp, 170)),
                         text_size=spx(exp, 22), text_colour=(190, 190, 190)).plot(scr)
        for label, _, pos in buttons:
            stimuli.Rectangle(size, colour=(70, 90, 140), position=pos).plot(scr)
            stimuli.TextLine(label, position=pos, text_size=spx(exp, 22),
                             text_colour=(255, 255, 255)).plot(scr)
        stimuli.TextBox(status, size=(spx(exp, 900), spx(exp, 120)), position=(0, spx(exp, -230)),
                        text_size=spx(exp, 16),
                        text_colour=(160, 220, 160), text_justification=1).plot(scr)
        scr.present()

    exp.mouse.show_cursor()
    keymap = {K.K_1: "combined", K.K_2: "separate", K.K_3: "quit",
              K.K_KP1: "combined", K.K_KP2: "separate", K.K_KP3: "quit"}
    while True:
        draw()
        choice = None
        exp.keyboard.clear()
        while choice is None:
            key = exp.keyboard.check(list(keymap))
            if key is not None:
                choice = keymap[key]
            elif exp.mouse.check_button_pressed(0):
                x, y = exp.mouse.position
                for _, action, (bx, by) in buttons:
                    if abs(x - bx) <= size[0] / 2 and abs(y - by) <= size[1] / 2:
                        choice = action
                while exp.mouse.check_button_pressed(0):   # wait for release
                    exp.clock.wait(10)
            else:
                exp.clock.wait(10)
        if choice == "quit":
            break
        written = export_session(session, choice)
        status = "Saved:\n" + "\n".join(str(p) for p in written)
    exp.mouse.hide_cursor()


# ----------------------------------------------------------------- launcher
def parse_args(argv=None, with_experiments=False):
    p = argparse.ArgumentParser()
    p.add_argument("--participant", help="participant id (asked in the window if omitted)")
    p.add_argument("--dev", action="store_true", help="windowed mode, for testing")
    p.add_argument("--fast", action="store_true",
                   help="timings x0.1 (debugging only - flagged in the CSV, never for real data)")
    p.add_argument("--simulate", action="store_true",
                   help="a fake participant answers (to test the pipeline)")
    p.add_argument("--no-opengl", action="store_true",
                   help="software rendering (use if the window fails to open on an old PC)")
    p.add_argument("--target", choices=["auto", "square", "circle"], default="auto",
                   help="Exp. 5 only: target shape (auto = balanced by participant number)")
    if with_experiments:
        p.add_argument("--experiments", nargs="*", default=None,
                       help="ids to run, e.g. exp4 exp5 (default: all found)")
        p.add_argument("--shuffle", action="store_true", help="random experiment order")
    return p.parse_args(argv)


def launch(modules, args):
    """Open the window once, run every module in sequence, then the end screen."""
    control.defaults.event_logging = 0
    if getattr(args, "no_opengl", False):
        control.defaults.opengl = 0
    if args.dev or args.fast or args.simulate:
        control.set_develop_mode(True)
    exp = design.Experiment("Guan & Firestone replication",
                            background_colour=S.BG_COLOUR, foreground_colour=(230, 230, 230))
    control.initialize(exp)
    exp.mouse.hide_cursor()

    pid = args.participant or _ask(exp, "Participant ID:", "")
    while not pid:
        pid = _ask(exp, "Participant ID (required):", "")

    session = Session(pid, dev=args.dev or args.fast or args.simulate,
                      simulate=args.simulate, fast=args.fast)
    session.display_scale = display_scale(exp)
    session.target_arg = getattr(args, "target", "auto")
    if args.simulate:
        from tetris.scripts.gonogo import SimulatedResponder
        session.responder = SimulatedResponder()

    for i, mod in enumerate(modules):
        mod.run(exp, session)
        if i < len(modules) - 1 and not args.simulate:
            show_text(exp, "Short break.\n\nTake a moment to rest your eyes.\n"
                           "The next task will start when you press SPACE.")
    end_screen_fn = (lambda: None) if args.simulate else (lambda: end_screen(exp, session))
    end_screen_fn()
    control.end(goodbye_text="Goodbye", goodbye_delay=300)
    return session


def run_standalone(module):
    launch([module], parse_args())


def discover(ids=None):
    """Import every exp*.py found next to main.py (peers just drop their file in)."""
    sys.path.insert(0, str(C.ROOT))
    names = sorted(p.stem for p in C.ROOT.glob("exp[0-9]*.py"))
    mods = []
    for n in names:
        m = importlib.import_module(n)
        if ids is None or m.EXPERIMENT_ID in ids:
            mods.append(m)
    return mods