import expyriment as xp
import os

exp = xp.design.Experiment(name = "Tetris Visual Task")
xp.control.initialize(exp)

# helper function to load images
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


# welcome and instruction screen
welcome_screen = xp.stimuli.TextScreen(
    heading="Welcome to Tetris challenge"
    text=(
        "You will see a series of images presenting tertris blocks, with bottom blocks only, bottom blocks with matching blocks or no match blocks.\n\n"
        "You will determine which images present matching blocks.\n\n"
        "Press SPACEBAR to continue"
    ),
    heading_size = 32,
    text_size = 22
)
rules_screen = xp.stimuli.TextScreen(
    heading="How to Play",
    text=(
        "The task is organized into several short blocks.\n\n"
        "• MATCH (the piece fits cleanly into the gap): Press SPACEBAR as quickly as you can.\n"
        "• MISMATCH (the piece does NOT fit): Do NOTHING and wait for the next trial.\n\n"
        "When you are ready to begin, press SPACEBAR."
    ),
    heading_size=32,
    text_size=22
)

welcome_screen.preload()
rules_screen.preload()

xp.control.start(skip_ready_signal=True)

welcome_screen.present()
exp.keyboard.wait(xp.misc.constants.K_SPACE)

rules_screen.present()
exp.keyboard.wait(xp.misc.constants.K_SPACE)


xp.control.end()