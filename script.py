
import expyriment
from expyriment import design, control, stimuli
from expyriment.misc.constants import K_SPACE
import random
import time
import csv
import os

# =====================================================
# 1. EXPERIMENT PARAMETERS
# =====================================================

EXP_NAME = "Tetris Completion 3D Shift"

STIMULI_DIR = "/Users/arun/Desktop/cogsup/M1S1/ExpApproach/tetris/exp3b/stimulus"
OUTPUT_DIR = "/Users/arun/Desktop/cogsup/M1S1/ExpApproach/tetris/exp3b"

N_TRIALS_PER_TYPE = 6
TARGET_REPEATS = 2
FILLER_REPEATS = 2

STIMULUS_DURATION = 600       # milliseconds
ITI = 1200                    # milliseconds

TARGET = "square"
NONTARGET = "bottom"

os.makedirs(OUTPUT_DIR, exist_ok=True)


# =====================================================
# 2. INITIALISE EXPYRIMENT
# =====================================================

exp = design.Experiment(name=EXP_NAME)

control.initialize(exp)


# =====================================================
# 3. GENERATE EXPERIMENTAL TRIALS
# =====================================================

def generate_trials():

    trial_groups = []

    conditions = ["match", "mismatch"]

    # -----------------------------------------------
    # A. Experimental trials: match/mismatch + target
    # -----------------------------------------------

    for condition in conditions:

        for i in range(1, N_TRIALS_PER_TYPE + 1):

            preceding_trial = {
                "condition": condition,
                "trial_id": i,
                "image": f"{condition}_{i}.png"
            }

            target_trial = {
                "condition": "target",
                "trial_id": 0,
                "image": "square.png"
            }

            # Keep each preceding stimulus and target together
            for _ in range(TARGET_REPEATS):

                trial_groups.append([
                    preceding_trial.copy(),
                    target_trial.copy()
                ])

    # -----------------------------------------------
    # B. Match/mismatch filler trials
    # -----------------------------------------------

    for condition in conditions:

        for i in range(1, N_TRIALS_PER_TYPE + 1):

            filler_trial = {
                "condition": condition + "_filler",
                "trial_id": i,
                "image": f"{condition}_{i}.png"
            }

            for _ in range(FILLER_REPEATS):

                trial_groups.append([filler_trial.copy()])

    # -----------------------------------------------
    # C. Non-target filler trials
    # -----------------------------------------------

    for i in range(1, N_TRIALS_PER_TYPE + 1):

        filler_trial = {
            "condition": "nontarget_filler",
            "trial_id": 0,
            "image": f"bottom_{i}.png"
        }

        for _ in range(FILLER_REPEATS):

            trial_groups.append([filler_trial.copy()])

    # -----------------------------------------------
    # D. Randomise trial groups
    # -----------------------------------------------

    random.shuffle(trial_groups)

    # Flatten while preserving the order within pairs

    trials = []

    for group in trial_groups:
        trials.extend(group)

    return trials


# =====================================================
# 4. LOAD AND PRELOAD STIMULUS IMAGES
# =====================================================

def load_stimuli(trials):

    image_library = {}

    filenames = set(
        trial["image"] for trial in trials
    )

    for filename in filenames:

        path = os.path.join(STIMULI_DIR, filename)

        if not os.path.exists(path):
            raise FileNotFoundError(
                f"Missing stimulus image: {path}"
            )

        picture = stimuli.Picture(path)
        picture.preload()

        image_library[filename] = picture

    return image_library


# =====================================================
# 5. DISPLAY INSTRUCTIONS
# =====================================================

def show_instructions():

    welcome_screen = stimuli.TextScreen(
        heading="Welcome to Tetris Challenge",
        text = """

    You will see different 3D block arrangements.

    Your task is to detect the completed square.

    Press SPACEBAR whenever you see the exact
    target shape shown below.

    Do NOT press the spacebar for other shapes.

    The images will appear briefly.

    Please respond as quickly and accurately as possible.

    

    Press SPACEBAR to begin.
    """,
    heading_size=56,
        text_size=36)

    welcome_screen.present()

    exp.keyboard.wait(keys=[K_SPACE])


# =====================================================
# 6. PRESENT ONE TRIAL AND COLLECT RESPONSE
# =====================================================

def present_trial(trial, picture):

    # Present stimulus
    picture.present()

    # Start reaction-time clock
    start_time = time.perf_counter()

    response = 0
    reaction_time = None

    # Accept responses only during stimulus presentation
    while (
        time.perf_counter() - start_time
        < STIMULUS_DURATION / 1000
    ):

        pressed_keys = exp.keyboard.check(
    keys=[K_SPACE]
)

        if pressed_keys:

            response = 1

            reaction_time = (
        time.perf_counter() - start_time
    ) * 1000

            break

    # Calculate accuracy
    is_target = trial["condition"] == "target"

    if is_target and response == 1:
        accuracy = "hit"

    elif is_target and response == 0:
        accuracy = "miss"

    elif not is_target and response == 1:
        accuracy = "false_alarm"

    else:
        accuracy = "correct_rejection"

    # Clear stimulus
    blank = stimuli.BlankScreen()
    blank.present()

    # Inter-trial interval
    exp.clock.wait(ITI)

    return response, reaction_time, accuracy


# =====================================================
# 7. RUN EXPERIMENT
# =====================================================

def run_experiment():

    trials = generate_trials()

    total_trials = len(trials)

    print("Total trials:", total_trials)

    image_library = load_stimuli(trials)

    show_instructions()

    results = []

    start_experiment = time.perf_counter()

    previous_condition = ""

    for trial_number, trial in enumerate(trials, start=1):

        print(
            f"Trial {trial_number}/{total_trials}: "
            f"{trial['condition']}"
        )

        picture = image_library[trial["image"]]

        # Present trial and collect response
        response, rt, accuracy = present_trial(
            trial,
            picture
        )

        # Store trial data
        results.append({

            "trial_number": trial_number,

            "trial_id": trial["trial_id"],

            "condition": trial["condition"],

            "image_name": trial["image"],

            "previous_condition": previous_condition,

            "response": response,

            "reaction_time_ms": rt,

            "accuracy": accuracy,

            "target": TARGET

        })

        previous_condition = trial["condition"]

    total_time = (
        time.perf_counter() - start_experiment
    )

    # Save experimental data
    save_data(results)

    # Display completion message
    completion = stimuli.TextScreen(
        "Experiment completed",
        "Thank you for participating!\n\n"
        f"Total trials: {total_trials}\n"
        f"Experiment duration: {total_time:.2f} seconds"
    )

    completion.present()

    exp.keyboard.wait()


# =====================================================
# 8. SAVE DATA
# =====================================================

def save_data(results):

    filename = os.path.join(
        OUTPUT_DIR,
        "tetris_results.csv"
    )

    fieldnames = [
        "trial_number",
        "trial_id",
        "condition",
        "image_name",
        "previous_condition",
        "response",
        "reaction_time_ms",
        "accuracy",
        "target"
    ]

    with open(
        filename,
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(results)

    print("Data saved to:", filename)


# =====================================================
# 9. START EXPERIMENT
# =====================================================

try:

    control.start(skip_ready_screen=True)

    run_experiment()

finally:

    control.end()
