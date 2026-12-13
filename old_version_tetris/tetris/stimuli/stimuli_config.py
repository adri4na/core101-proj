from pathlib import Path

ROOT = Path(__file__).resolve().parent

STIM_DIR = ROOT / "stimuli_images"

CELL_PX = 36             # size of one small square (the 5x5 block is 5 cells)
GRID = 5                 # target = 5 x 5 block of small squares
GAP_CELLS = 1            # floating piece / right half is displaced by 1 cell

BG_COLOUR = (40, 40, 40)
FRAME_COLOUR = (110, 110, 110)
HIT_COLOUR = (60, 200, 80)       # green flash: correct target detection
FA_COLOUR = (220, 50, 50)        # red flash: false alarm

TILE_GREY = 150

EXP6_SQUARE_MATCHES = ["J", "O", "I_v", "T"]
EXP6_CIRCLE_MATCHES = ["tab", "wave", "step", "straight"]
