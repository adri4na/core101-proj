import expyriment as xp
import os

exp = xp.design.Experiment(name = "Tetris Visual Task")
xp.control.initialize(exp)


# stim_dir = "Images"

# # tetris blocks
# # category 1: Bottom grids (botom_1.png to bottom_6.ong)
# bottoms = []
# for i in range(1, 7):
#     pic = xp.stimuli.Picture(os.path.join(stim_dir, f"bottom_{i}.png"))
#     pic.preload()
#     bottoms.append(pic)


# # category 2: match grids (match_1.png to match_6.png)
# matches = []
# for i in range(1, 7):
#     pic = xp.stimuli.Picture(os.path(stim_dir, f"match_{i}.png"))
#     pic.preload()
#     matches.append(pic)

# # category 3: Mismatch grids (mismatch_1.png to mismatch_6.png)
# mismatches = []
# for i in range(1, 7):  
#     pic = xp.stimuli.Picture((f"mismatch_{i}.png"))
#     pic.preload()
#     mismatches.append(pic)

# # Category 4: Normal square
# normal_square = xp.stimuli.Picture("square.png")
# normal_square.preload()

# helper function
stim_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Images")

def load_category(prefix, count):
    stimuli_list = []
    for i in range(1, count + 1):
        filepath = os.path.join(stim_dir, f"{prefix}_{i}.png")
        pic = xp.stimuli.Picture(filepath)
        pic.preload()
        stimuli_list.append(pic)
    return stimuli_list

bottoms = load_category("bottom", 6)
matches = load_category("match", 6)
mismatches = load_category("mismatch", 6)

square = xp.stimuli.Picture(os.path.join(stim_dir, "square.png"))
square.preload()


