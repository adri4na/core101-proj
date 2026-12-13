"""
Stimulus generator for the Guan & Firestone (2020) replication.

Every stimulus is drawn into ONE canvas of fixed size, with the 5x5 "block"
always at the same place, so that all images (squares, circles, pieces) share the
same position on screen and the same low-level layout.

Two stimulus families
---------------------
* SQUARE (Exp. 1-3, 5): a 5x5 block of raised grey squares. A Tetris-like piece
  (tetromino) is removed from the TOP of the block. In the *potential* image the
  piece floats one cell above the block, so that a vertical translation would
  rebuild the full square. In the *no potential* image the floating piece comes
  from ANOTHER family (cyclic shuffle), so it can never rebuild the square, but
  every low-level property (pieces, blocks, positions) is exactly the same
  across conditions, as in the paper.
* CIRCLE (Exp. 4-6): a disc "cut out of" the same 5x5 grid of squares, divided
  into a LEFT and a RIGHT half along a cut profile. In the *potential* image the
  two halves share the same cut profile, and the right half is displaced
  horizontally by one cell, so that a horizontal translation rebuilds the disc.
  In the *no potential* image the right half has the cut profile of ANOTHER
  family, so the halves cannot fit.

NOTE: the original figures (Fig. 2A / 3D) are not available as vector files, so
the exact tetromino positions and circle cut profiles are a faithful
reconstruction from the paper's description, not a pixel copy. Peers coding
Exp. 1-3 and 6 should import THIS module so that all experiments share the
same stimuli.

Run `python stimuli_factory.py` to write every image and a contact sheet to
stimuli_cache/ for visual inspection.
"""
import numpy as np
from pathlib import Path
from PIL import Image

import stimuli_config as C

CELL = C.CELL_PX
G = C.GRID
GAP = C.GAP_CELLS

MAX_PIECE_ROWS = 4

# Square canvas
CANVAS_SIZE_CELLS = 12
W = H = CANVAS_SIZE_CELLS * CELL

# Centre the complete square stimulus vertically and horizontally
BLOCK_COL0 = (CANVAS_SIZE_CELLS - G) // 2

BLOCK_ROW0 = (
    CANVAS_SIZE_CELLS - G + MAX_PIECE_ROWS + GAP
) // 2

FRAME_PX = 4

# ---------------------------------------------------------------- families
# Tetrominoes, as (col, row) cells inside the 5x5 grid. Every column of every
# piece starts at row 0 (the top), so each one can be lifted straight up.
SQUARE_PIECES = {
    "I_h": [(1, 0), (2, 0), (3, 0), (4, 0)],
    "I_v": [(2, 0), (2, 1), (2, 2), (2, 3)],
    "O":   [(3, 0), (4, 0), (3, 1), (4, 1)],
    "T":   [(1, 0), (2, 0), (3, 0), (2, 1)],
    "L":   [(0, 0), (1, 0), (2, 0), (0, 1)],
    "J":   [(2, 0), (3, 0), (4, 0), (4, 1)],
}
SQUARE_FAMILIES = list(SQUARE_PIECES)

# Cut profiles: x-position of the cut (in cells, 2.5 = middle of the disc) as a
# function of y. Any function of y alone can be closed by a pure horizontal slide.
def _tri(t):
    return 2 * np.abs((t % 2) - 1) - 1

def _tab(y):
    """One complete tile sticks out on the middle row.

    The plain cut is at a tile edge (x = 3), so neither half is sliced through
    a tile. The middle row moves that edge left by one tile.
    """
    base = 0.5
    return np.where((y >= 2) & (y < 3), base - 1.0, base)

CIRCLE_CUTS = {
    "straight": lambda y: 0 * y,
    "zigzag":   lambda y: 0.7 * _tri(y / 1.25),
    "wave":     lambda y: 0.7 * np.sin(2 * np.pi * y / 2.5),
    "slant":    lambda y: 0.3 * (y - 2.5),
    "step":     lambda y: np.where(np.floor(y) % 2 == 0, 0.6, -0.6),
    "bump":     lambda y: 0.9 * np.sin(np.pi * y / G),
    "tab":      _tab,
}
# Exp. 4 uses the first six. tab is the blocky one-tile notch from the original Exp. 6.
CIRCLE_FAMILIES = ["straight", "zigzag", "wave", "slant", "step", "bump"]


def partner(families, fam):
    """Family whose piece is paired with `fam` in the NO-POTENTIAL condition
    (cyclic shift = a derangement: nobody keeps its own piece)."""
    i = families.index(fam)
    return families[(i + 1) % len(families)]


# ----------------------------------------------------------------- textures
def _tile_texture():
    """5x5 lattice of raised grey squares (bevelled, lightly textured)."""
    n = G * CELL
    yy, xx = np.mgrid[0:n, 0:n]
    lx, ly = xx % CELL, yy % CELL
    d = np.stack([ly, lx, CELL - 1 - ly, CELL - 1 - lx])      # top,left,bottom,right
    nearest = d.argmin(axis=0)
    bevel = max(3, CELL // 9)
    rng = np.random.default_rng(1)                            # same texture every run
    img = C.TILE_GREY + rng.normal(0, 4, (n, n))
    edge = d.min(axis=0) < bevel
    img = np.where(edge & (nearest <= 1), C.TILE_GREY + 55, img)   # lit edges
    img = np.where(edge & (nearest >= 2), C.TILE_GREY - 55, img)   # shaded edges
    return np.repeat(np.clip(img, 0, 255)[:, :, None], 3, axis=2)

TEXTURE = _tile_texture()


def _cells_alpha(cells):
    m = np.zeros((G, G))
    for c, r in cells:
        m[r, c] = 1
    return np.kron(m, np.ones((CELL, CELL)))


def _disc_halves(family, ss=4):
    """Anti-aliased coverage masks (left, right) for the disc cut by `family`."""
    n = G * CELL * ss
    yy, xx = np.mgrid[0:n, 0:n]
    x, y = (xx + 0.5) / (CELL * ss), (yy + 0.5) / (CELL * ss)
    disc = (x - G / 2) ** 2 + (y - G / 2) ** 2 <= (G / 2) ** 2
    cut = G / 2 + CIRCLE_CUTS[family](y[:, 0])[:, None]
    left = disc & (x < cut)
    right = disc & (x >= cut)
    down = lambda m: m.reshape(G * CELL, ss, G * CELL, ss).mean(axis=(1, 3))
    return down(left), down(right)

_HALF_CACHE = {f: _disc_halves(f) for f in CIRCLE_CUTS}


# ------------------------------------------------------------------ drawing
def _new_canvas():
    return np.ones((H, W, 3)) * np.array(C.BG_COLOUR, dtype=float)


# Face colour of a tinted tile. Lighter and darker bevels keep the grey texture's shading.
COLOUR_RGB = {"blue": (40, 160, 230), "yellow": (230, 190, 40)}


_TINT_CACHE = {}


def tinted_texture(colour):
    """Same raised tiles as the grey stimuli, recoloured. Background is not tinted."""
    if colour not in _TINT_CACHE:
        lum = TEXTURE[:, :, :1] / float(C.TILE_GREY)
        _TINT_CACHE[colour] = np.clip(lum * np.array(COLOUR_RGB[colour], dtype=float), 0, 255)
    return _TINT_CACHE[colour]


def _paste(canvas, alpha, col_cells, row_cells, texture=None):
    x0, y0 = int(round(col_cells * CELL)), int(round(row_cells * CELL))
    n = G * CELL
    assert 0 <= x0 and x0 + n <= W and 0 <= y0 and y0 + n <= H, "sprite outside canvas"   
    region = canvas[y0:y0 + n, x0:x0 + n]
    tex = TEXTURE if texture is None else texture
    region[:] = region * (1 - alpha[:, :, None]) + tex * alpha[:, :, None]


def _piece_rows(fam):
    return max(r for _, r in SQUARE_PIECES[fam]) + 1


def _with_frame(canvas, colour):
    out = canvas.copy()
    out[:FRAME_PX, :] = colour
    out[-FRAME_PX:, :] = colour
    out[:, :FRAME_PX] = colour
    out[:, -FRAME_PX:] = colour
    return out.clip(0, 255).astype(np.uint8)


# ---- square family ---------------------------------------------------------
def draw_square(block_family=None, piece_family=None, texture=None, piece_col_offset=0):
    """
    block_family: which tetromino-shaped hole is removed from the block.
    piece_family: which tetromino floats above the block.
    piece_col_offset: horizontal displacement of the floating piece,
                      measured in grid cells.
                      Negative = left, positive = right.
    texture: tile image (default grey). Exp. 6 passes a blue or yellow tint.
    """

    c = _new_canvas()
    full = np.ones((G, G))

    if block_family is not None:
        for col, row in SQUARE_PIECES[block_family]:
            full[row, col] = 0

    # The bottom block never moves
    _paste(
        c,
        np.kron(full, np.ones((CELL, CELL))),
        BLOCK_COL0,
        BLOCK_ROW0,
        texture
    )

    if piece_family is not None:
        top = BLOCK_ROW0 - GAP - _piece_rows(piece_family)

        # Only the floating tetromino moves
        _paste(
            c,
            _cells_alpha(SQUARE_PIECES[piece_family]),
            BLOCK_COL0 + piece_col_offset,
            top,
            texture
        )

    return c


# ---- circle family ---------------------------------------------------------
# tab and step reach into the normal 1-cell gap. Half a tile more air separates
# them, and both halves shift so the pair stays centred on the canvas.
WIDE_GAP_FAMILIES = {"tab", "step"}
WIDE_GAP = GAP + 0.5


def draw_circle(left_family=None, right_family=None, whole=False, texture=None):
    """Whole disc, or left half (cut profile `left_family`) and/or right half
    (profile `right_family`, displaced to the right).
    texture: tile image (default grey). Exp. 6 passes a blue or yellow tint."""
    c = _new_canvas()
    if whole:
        left, right = _HALF_CACHE["straight"]
        _paste(c, left + right, BLOCK_COL0, BLOCK_ROW0, texture)
        return c
    wide = bool({left_family, right_family} & WIDE_GAP_FAMILIES)
    gap = WIDE_GAP if wide else GAP
    left_col = BLOCK_COL0
    if wide and left_family is not None and right_family is not None:
        left_col = (CANVAS_SIZE_CELLS - G - gap) / 2
    if left_family is not None:
        _paste(c, _HALF_CACHE[left_family][0], left_col, BLOCK_ROW0, texture)
    if right_family is not None:
        _paste(c, _HALF_CACHE[right_family][1], left_col + gap, BLOCK_ROW0, texture)
    return c


# ------------------------------------------------------------------ library
VARIANTS = {"neutral": C.FRAME_COLOUR, "hit": C.HIT_COLOUR, "fa": C.FA_COLOUR}


class StimulusLibrary:
    """Writes each stimulus three times (grey / green / red border) as PNG, so
    that border-flash feedback is a single, fast screen swap during the task."""

    def __init__(self, out_dir=None):
        self.dir = Path(out_dir or C.STIM_DIR)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.keys = {}

    def add(self, key, canvas):
        if key in self.keys:
            return key
        for variant, colour in VARIANTS.items():
            path = self.dir / f"{key}__{variant}.png"
            Image.fromarray(_with_frame(canvas, colour)).save(path)
        self.keys[key] = True
        return key

    def path(self, key, variant="neutral"):
        return str(self.dir / f"{key}__{variant}.png")

    # ---- convenience builders (return the key) ----
    def blank(self):
        return self.add("blank", _new_canvas())

    def square_target(self):
        return self.add("sq_target", draw_square())

    def _colour_texture(self, colour):
        assert colour in COLOUR_RGB
        return tinted_texture(colour)

    def square_target_colour(self, colour):
        """Complete 5x5 square in blue or yellow (Exp. 6 colour task)."""
        return self.add(f"sq_target_{colour}", draw_square(texture=self._colour_texture(colour)))

    def square_potential_colour(self, fam, colour):
        """Tetromino that can rebuild the square, in blue or yellow."""
        return self.add(f"sq_pot_{fam}_{colour}",
                        draw_square(fam, fam, texture=self._colour_texture(colour)))

    def circle_target_colour(self, colour):
        """Complete disc in blue or yellow."""
        return self.add(f"ci_target_{colour}",
                        draw_circle(whole=True, texture=self._colour_texture(colour)))

    def circle_potential_colour(self, fam, colour):
        """Two halves with the same cut, in blue or yellow, so a slide rebuilds the disc."""
        return self.add(f"ci_pot_{fam}_{colour}",
                        draw_circle(fam, fam, texture=self._colour_texture(colour)))

    def square_potential(self, fam):
        return self.add(f"sq_pot_{fam}", draw_square(fam, fam))

    def square_nopotential(self, block_fam, piece_fam):
        assert block_fam != piece_fam
        return self.add(f"sq_nopot_{block_fam}_{piece_fam}", draw_square(block_fam, piece_fam))

    def square_bottom_only(self, fam):
        return self.add(f"sq_bottom_{fam}", draw_square(fam, None))

    # EXPERIMENT 2: Rotate entire stimulus 90 degrees CCW

    def square_rotated(self, block_fam=None, piece_fam=None):
        canvas = draw_square(block_fam, piece_fam)
        rotated = np.rot90(canvas, k=1)

        key = f"sq_exp2_{block_fam}_{piece_fam}"
        return self.add(key, rotated)


    # EXPERIMENT 3A: Shift floating piece left by 1 cell

    def square_exp3a(self, block_fam, piece_fam):
        canvas = draw_square(
            block_fam, piece_fam,
            piece_col_offset=-1
        )

        key = f"sq_exp3a_{block_fam}_{piece_fam}"
        return self.add(key, canvas)


    # EXPERIMENT 3B: Shift floating piece left by 2 cells

    def square_exp3b(self, block_fam, piece_fam):
        canvas = draw_square(
            block_fam, piece_fam,
            piece_col_offset=-2
        )

        key = f"sq_exp3b_{block_fam}_{piece_fam}"
        return self.add(key, canvas)
    
    def circle_target(self):
        return self.add("ci_target", draw_circle(whole=True))

    def circle_potential(self, fam):
        return self.add(f"ci_pot_{fam}", draw_circle(fam, fam))

    def circle_nopotential(self, left_fam, right_fam):
        assert left_fam != right_fam
        return self.add(f"ci_nopot_{left_fam}_{right_fam}", draw_circle(left_fam, right_fam))

    def circle_piece(self, side, fam):
        assert side in ("L", "R")
        canvas = draw_circle(fam, None) if side == "L" else draw_circle(None, fam)
        return self.add(f"ci_piece_{side}_{fam}", canvas)


def _four_matches(names, allowed, label):
    """The Exp. 6 script uses exactly four match ids. Names must be known and distinct."""
    if len(names) != 4 or len(set(names)) != 4:
        raise ValueError(f"{label} must be 4 different names, got {list(names)}")
    unknown = [n for n in names if n not in allowed]
    if unknown:
        raise ValueError(f"Unknown {label}: {unknown}. Choose from {list(allowed)}")
    return list(names)


def build_exp6_stimuli(lib=None):
    """Write the 20 Exp. 6 images: 2 colours x (2 wholes + 4 square primes + 4 circle primes).

    Which four primes are used is EXP6_SQUARE_MATCHES and EXP6_CIRCLE_MATCHES in config.py.
    """
    squares = _four_matches(C.EXP6_SQUARE_MATCHES, SQUARE_PIECES, "EXP6_SQUARE_MATCHES")
    circles = _four_matches(C.EXP6_CIRCLE_MATCHES, CIRCLE_CUTS, "EXP6_CIRCLE_MATCHES")
    lib = lib or StimulusLibrary()
    keys = []
    for colour in COLOUR_RGB:
        keys.append(lib.square_target_colour(colour))
        keys.append(lib.circle_target_colour(colour))
        for fam in squares:
            keys.append(lib.square_potential_colour(fam, colour))
        for fam in circles:
            keys.append(lib.circle_potential_colour(fam, colour))
    return lib, keys


def build_contact_sheet(lib, keys, out_name="contact_sheet.png", ncols=6):
    """One PNG with every stimulus, for visual QA and for your report."""
    imgs = [Image.open(lib.path(k)) for k in keys]
    rows = (len(imgs) + ncols - 1) // ncols
    sheet = Image.new("RGB", (ncols * W, rows * H), C.BG_COLOUR)
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % ncols) * W, (i // ncols) * H))
    out = lib.dir / out_name
    sheet.save(out)
    return out



if __name__ == "__main__":

    lib = StimulusLibrary()

    # =====================================================
    # EXPERIMENT 1: ORIGINAL SQUARE STIMULI
    # =====================================================

    exp1_keys = [lib.square_target()]

    for fam in SQUARE_FAMILIES:
        other = partner(SQUARE_FAMILIES, fam)

        exp1_keys += [
            lib.square_potential(fam),
            lib.square_nopotential(fam, other),
            lib.square_bottom_only(fam)
        ]

    print("Experiment 1:", len(exp1_keys), "stimuli generated")


    # =====================================================
    # ORIGINAL CIRCLE STIMULI (EXPERIMENTS 4 AND 5)
    # =====================================================

    circle_keys = [lib.circle_target()]

    for fam in CIRCLE_FAMILIES:
        other = partner(CIRCLE_FAMILIES, fam)

        circle_keys += [
            lib.circle_potential(fam),
            lib.circle_nopotential(fam, other),
            lib.circle_piece("L", fam),
            lib.circle_piece("R", fam)
        ]

    print("Circle stimuli:", len(circle_keys), "generated")


    # =====================================================
    # EXPERIMENT 2: ROTATE 90 DEGREES COUNTERCLOCKWISE
    # =====================================================

    exp2_keys = [lib.square_rotated()]

    for fam in SQUARE_FAMILIES:
        other = partner(SQUARE_FAMILIES, fam)

        exp2_keys += [
            lib.square_rotated(fam, fam),
            lib.square_rotated(fam, other)
        ]

    print("Experiment 2:", len(exp2_keys), "stimuli generated")


    # =====================================================
    # EXPERIMENT 3A: SHIFT FLOATING PIECE ONE CELL LEFT
    # =====================================================

    exp3a_keys = []

    for fam in SQUARE_FAMILIES:
        other = partner(SQUARE_FAMILIES, fam)

        exp3a_keys += [
            lib.square_exp3a(fam, fam),
            lib.square_exp3a(fam, other)
        ]

    print("Experiment 3A:", len(exp3a_keys), "stimuli generated")


    # =====================================================
    # EXPERIMENT 3B: SHIFT FLOATING PIECE TWO CELLS LEFT
    # =====================================================

    exp3b_keys = []

    for fam in SQUARE_FAMILIES:
        other = partner(SQUARE_FAMILIES, fam)

        exp3b_keys += [
            lib.square_exp3b(fam, fam),
            lib.square_exp3b(fam, other)
        ]

    print("Experiment 3B:", len(exp3b_keys), "stimuli generated")


    # =====================================================
    # EXPERIMENT 6: COLOUR STIMULI
    # =====================================================

    lib, exp6_keys = build_exp6_stimuli(lib)

    print("Experiment 6:", len(exp6_keys), "stimuli generated")


    # =====================================================
    # GENERATE ALL CONTACT SHEETS
    # =====================================================

    sheets = [
        (exp1_keys, "exp1_contact_sheet.png"),
        (circle_keys, "circle_contact_sheet.png"),
        (exp2_keys, "exp2_contact_sheet.png"),
        (exp3a_keys, "exp3a_contact_sheet.png"),
        (exp3b_keys, "exp3b_contact_sheet.png"),
        (exp6_keys, "exp6_contact_sheet.png")
    ]

    for stimulus_keys, filename in sheets:
        output = build_contact_sheet(
            lib,
            stimulus_keys,
            filename,
            ncols=5
        )
        print("Contact sheet saved:", output)

    print("\nAll stimuli and contact sheets generated!")
