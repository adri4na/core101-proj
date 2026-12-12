"""
Shared settings for the Guan & Firestone (2020) replication.

Everything that peers may want to tweak lives here, so that all experiments
(1, 2, 3A, 3B, 4, 5, 6) use identical timing, sizes and file locations.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# ----------------------------------------------------------------- folders
DATA_DIR = ROOT / "data"                 # raw data, written trial by trial
STIM_DIR = ROOT / "stimuli_cache"        # PNGs generated at start-up
EXPORT_DIR = None                        # None -> ~/Desktop if it exists, else ./exports

# ------------------------------------------------------------------ timing
# (from Experiment 1 of the paper; all later experiments reuse them)
STIM_MS = 600            # image on screen
BLANK_MS = 1200          # blank frame after the image
RESPONSE_WINDOW_MS = STIM_MS + BLANK_MS   # responses accepted for 1,800 ms
FEEDBACK_MS = 200        # green / red border flash
DEV_TIMING_SCALE = 0.1   # used only with --fast (debugging, NEVER for real data)

# ----------------------------------------------------------------- stimuli
CELL_PX = 36             # size of one small square (the 5x5 block is 5 cells)
GRID = 5                 # target = 5 x 5 block of small squares
GAP_CELLS = 1            # floating piece / right half is displaced by 1 cell
BG_COLOUR = (40, 40, 40)
FRAME_COLOUR = (110, 110, 110)
HIT_COLOUR = (60, 200, 80)       # green flash: correct target detection
FA_COLOUR = (220, 50, 50)        # red flash: false alarm
TILE_GREY = 150

# --------------------------------------------------------------- experiment 4
EXP4_N_TARGET = 24
EXP4_REPS_PER_PAIR = 4           # 6 pairs x 4 = 24 potential trials (same for no potential)
EXP4_REPS_PER_PIECE = 2          # 12 half-circle images x 2 = 24 piece trials

# --------------------------------------------------------------- experiment 5
EXP5_SQUARE_FAMILIES = ["O", "T", "L", "I_h"]       # 4 tetromino families
EXP5_CIRCLE_FAMILIES = ["straight", "zigzag", "wave", "slant"]   # 4 circle cut profiles
EXP5_N_TARGET = 24
EXP5_REPS_POTENTIAL = 6          # 4 images x 6 = 24 potential trials
EXP5_REPS_NO_POTENTIAL = 6       # 4 images x 6 = 24 no-potential trials
EXP5_REPS_BOTTOM_ONLY = 6        # 4 images x 6 = 24 filler trials (block with a hole)
EXP5_REPS_PIECE = 3              # 8 half-circle images x 3 = 24 filler trials

# --------------------------------------------------------------- experiment 6
# Four prime shapes, chosen here. Change the lists and re-run stimuli_factory.py.
# Squares: I_h  I_v  O  T  L  J
# Circles: straight  zigzag  wave  slant  step  bump  tab
#   tab = one complete tile sticks out on the middle row (original circle match 1 and 2)
# Defaults follow the original Exp. 6 square pieces.
EXP6_SQUARE_MATCHES = ["J", "O", "I_v", "T"]
EXP6_CIRCLE_MATCHES = ["tab", "wave", "step", "straight"]

# ------------------------------------------------------------------- texts
TEXT_SIZE = 22
ENDSCREEN_TITLE = "Thank you!"
