import expyriment as xp
import os
import csv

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

blank = xp.stimuli.BlankScreen()
blank.preload()


# randomise the 84 trials

block = xp.design.Block(name="Main Block")

# helper function to add trials and conditions
def add_trials(stim_list, condition_name, reps, duration_ms):
    for idx, stim in enumerate(stim_list, start=1):
        for _ in range(reps):
            trial = xp.design.Trial()
            trial.set_factor("condition", condition_name)
            trial.set_factor("stim_id", f"{condition_name}_{idx}")
            trial.set_factor("duration", duration_ms)
            trial.add_stimulus(stim)
            block.add_trial(trial)

# 24 Target trials (square.png x 24)
reps = 24
duration_ms=800

add_trials([square], "target", reps=reps, duration_ms=duration_ms)

# 24 Potential trials (matches: 6 images x 4 reps)
add_trials(matches, "potential", reps=reps, duration_ms=duration_ms)

# 24 No-potential trials (mismatches: 6 images x 4 reps)
add_trials(mismatches, "no_potential", reps=reps, duration_ms=duration_ms)

# 12 Bottom-only trials (bottoms: 6 images x 2 reps)
add_trials(bottoms, "bottom_only", reps=reps, duration_ms=duration_ms)

# Randomize all 84 trials
block.shuffle_trials()
exp.add_block(block)




# welcome and instruction screen
screen_w, screen_h = exp.screen.size
box_size = (int(screen_w * 0.88), int(screen_h * 0.88))

welcome_screen = xp.stimuli.TextScreen(
    heading="Welcome to Tetris challenge",
    text=(
        "You will see a series of images presenting tertris blocks, with bottom blocks only, bottom blocks with matching blocks or no match blocks.\n\n"
        "You will determine which images present matching blocks.\n\n"
        "Press SPACEBAR to continue"
    ),
    heading_size = 56,
    text_size = 36,
    size = box_size
)
rules_screen = xp.stimuli.TextScreen(
    heading="How to Play",
    text=(
        "The task is organized into several short blocks.\n\n"
        "• MATCH (the piece fits cleanly into the gap): Press SPACEBAR as quickly as you can.\n"
        "• MISMATCH (the piece does NOT fit): Do NOTHING and wait for the next trial.\n\n"
        "When you are ready to begin, press SPACEBAR."
    ),
    heading_size=56,
    text_size=36,
    size = box_size
)

welcome_screen.preload()
rules_screen.preload()

# Run Experiment
xp.control.start(skip_ready_screen=True)

welcome_screen.present()
exp.keyboard.wait(xp.misc.constants.K_SPACE)

rules_screen.present()
exp.keyboard.wait(xp.misc.constants.K_SPACE)

base_dir = os.path.dirname(os.path.abspath(__file__))
csv_filename = os.path.join(base_dir, f"subject_{exp.subject}_trials.csv")

with open(csv_filename, mode="w", newline="") as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(["subject_id", "trial_num", "condition", "stim_id", "key_pressed", "rt_ms", "correct"])

    for trial_num, trial in enumerate(block.trials, start=1):
        duration = trial.get_factor("duration")
        condition = trial.get_factor("condition")
        stim_id = trial.get_factor("stim_id")

        # Present stimulus for up to 800 ms; advances immediately on SPACEBAR
        trial.stimuli[0].present()
        key, rt = exp.keyboard.wait(
            keys=[xp.misc.constants.K_SPACE],
            duration=duration,
            process_control_events=True
        )

        # Immediately show 1200 ms blank screen
        blank.present()
        exp.clock.wait(1200)

        # Score response:
        # True if spacebar clicked on matches ("potential") or "target",
        # False if spacebar clicked on "no_potential" (mismatch) or "bottom_only"
        did_press = key is not None
        if condition in ["potential", "target"]:
            correct = did_press
        else:  # "no_potential" or "bottom_only"
            correct = not did_press

        writer.writerow([exp.subject, trial_num, condition, stim_id, key, rt, correct])

xp.control.end()



