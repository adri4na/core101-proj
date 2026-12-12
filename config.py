# configuration
import os
import csv
import expyriment as xp

# Shared parameters
STIM_DURATION_MS = 600
BLANK_DURATION_MS = 1200
FEEDBACK_DURATION_MS = 500
BORDER_THICKNESS_PX = 20

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STIM_DIR = os.path.join(BASE_DIR, "squares")


def load_category(prefix, count, rotation=0):
    stimuli_list = []
    for i in range(1, count + 1):
        filepath = os.path.join(STIM_DIR, f"{prefix}_{i}.png")
        pic = xp.stimuli.Picture(filepath)
        if rotation != 0:
            pic.rotate(rotation)
        pic.preload()
        stimuli_list.append(pic)
    return stimuli_list


def run_experiment(exp_name="Tetris Visual Task", rotation=0, file_prefix="exp"):
    exp = xp.design.Experiment(name=exp_name)
    xp.control.initialize(exp)

    # Load images (rotated if rotation != 0)
    bottoms = load_category("bottom", 6, rotation=rotation)
    matches = load_category("match", 6, rotation=rotation)
    mismatches = load_category("mismatch", 6, rotation=rotation)

    square = xp.stimuli.Picture(os.path.join(STIM_DIR, "square.png"))
    if rotation != 0:
        square.rotate(rotation)
    square.preload()

    blank = xp.stimuli.BlankScreen()
    blank.preload()

    # Create and preload hollow feedback borders after screen initialization
    screen_w, screen_h = exp.screen.size
    border_size = (screen_w - BORDER_THICKNESS_PX, screen_h - BORDER_THICKNESS_PX)

    green_border = xp.stimuli.Rectangle(
        size=border_size,
        colour=xp.misc.constants.C_GREEN,
        line_width=BORDER_THICKNESS_PX,
        position=(0, 0),
    )
    red_border = xp.stimuli.Rectangle(
        size=border_size,
        colour=xp.misc.constants.C_RED,
        line_width=BORDER_THICKNESS_PX,
        position=(0, 0),
    )
    green_border.preload()
    red_border.preload()

    # Randomise the 84 trials
    block = xp.design.Block(name="Main Block")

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
    add_trials([square], "target", reps=24, duration_ms=STIM_DURATION_MS)

    # 24 Potential trials (matches: 6 images x 4 reps)
    add_trials(matches, "potential", reps=4, duration_ms=STIM_DURATION_MS)

    # 24 No-potential trials (mismatches: 6 images x 4 reps)
    add_trials(mismatches, "no_potential", reps=4, duration_ms=STIM_DURATION_MS)

    # 12 Bottom-only trials (bottoms: 6 images x 2 reps)
    add_trials(bottoms, "bottom_only", reps=2, duration_ms=STIM_DURATION_MS)

    # Randomize all 84 trials
    block.shuffle_trials()
    exp.add_block(block)

    # Welcome, instruction, and save prompt screens
    box_size = (int(screen_w * 0.88), int(screen_h * 0.88))

    welcome_screen = xp.stimuli.TextScreen(
        heading="Welcome to Tetris challenge",
        text=(
            "You will see a series of images presenting tertris blocks, with bottom blocks only, bottom blocks with matching blocks or no match blocks.\n\n"
            "You will determine which images present target block.\n\n"
            "Press SPACEBAR to continue"
        ),
        heading_size=56,
        text_size=36,
        size=box_size,
    )

    rules_screen = xp.stimuli.TextScreen(
        heading="How to Play",
        text=(
            "The task is organized into several short blocks.\n\n"
            "Press SPACEBAR as QUICKLY as you can only when full tetris square is shown. \n\n"
            "When you are ready to begin, press SPACEBAR."
        ),
        heading_size=56,
        text_size=36,
        size=box_size,
    )

    save_prompt_screen = xp.stimuli.TextScreen(
        heading="Task Complete",
        text=(
            "Would you like to save your trial run?\n\n"
            "Press Y to Save  |  Press N to Discard"
        ),
        heading_size=56,
        text_size=36,
        size=box_size,
    )

    welcome_screen.preload()
    rules_screen.preload()
    save_prompt_screen.preload()

    # Run Experiment
    xp.control.start(skip_ready_screen=True)

    welcome_screen.present()
    exp.keyboard.wait(xp.misc.constants.K_SPACE)

    rules_screen.present()
    exp.keyboard.wait(xp.misc.constants.K_SPACE)

    # Store trial rows in memory until the block finishes
    trial_rows = []

    for trial_num, trial in enumerate(block.trials, start=1):
        duration = trial.get_factor("duration")
        condition = trial.get_factor("condition")
        stim_id = trial.get_factor("stim_id")

        # Present stimulus for up to duration; advances immediately on SPACEBAR
        trial.stimuli[0].present()
        key, rt = exp.keyboard.wait(
            keys=[xp.misc.constants.K_SPACE],
            duration=duration,
            process_control_events=True,
        )

        # Score response immediately on key press or timeout
        did_press = key is not None
        if condition == "target":
            correct = did_press
        else:  # "potential", "no_potential" or "bottom_only"
            correct = not did_press

        # Feedback only if the participant pressed
        if did_press:
            # Pressing on a target is correct (green); pressing on anything else is wrong (red)
            feedback_border = green_border if condition == "target" else red_border
            trial.stimuli[0].present(clear=True, update=False)
            feedback_border.present(clear=False, update=True)
            exp.clock.wait(FEEDBACK_DURATION_MS)
        # no press -> no border, go straight to the blank screen

        blank.present()
        exp.clock.wait(BLANK_DURATION_MS)

        # Then show blank screen before logging and advancing
        blank.present()
        exp.clock.wait(BLANK_DURATION_MS)

        trial_rows.append([
            exp.subject, rotation, trial_num,
            condition, stim_id, key, rt, correct
        ])

    # Ask participant if they want to save once all trials are complete
    save_prompt_screen.present()
    choice, _ = exp.keyboard.wait(
        keys=[xp.misc.constants.K_y, xp.misc.constants.K_n],
        process_control_events=True,
    )

    if choice == xp.misc.constants.K_y:
        csv_filename = os.path.join(BASE_DIR, f"{file_prefix}_subject_{exp.subject}_trials.csv")
        with open(csv_filename, mode="w", newline="") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                "subject_id", "rotation_deg", "trial_num",
                "condition", "stim_id", "key_pressed", "rt_ms", "correct"
            ])
            writer.writerows(trial_rows)

    xp.control.end()