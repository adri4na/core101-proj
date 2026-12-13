"""
Main experiment: runs several experiments in ONE session (one window, one participant
id, one session id), then shows the end screen with the save buttons.

    python main.py                          # every exp*.py found in this folder
    python main.py --experiments exp4 exp5  # only these
    python main.py --shuffle                # random order of experiments
    python main.py --dev                    # windowed, for testing
    python main.py --simulate --fast        # fake participant, fast: pipeline test

A peer's expN.py is picked up automatically as soon as it sits in this folder and
follows the contract described in common.py / exp_template.py.
"""
import random

import common


def main():
    args = common.parse_args(with_experiments=True)
    modules = common.discover(args.experiments)
    if not modules:
        raise SystemExit("No experiment found (looking for exp*.py next to main.py).")
    if args.shuffle:
        random.shuffle(modules)
    print("Running:", [m.EXPERIMENT_ID for m in modules])
    session = common.launch(modules, args)
    print("Data files:")
    for k, v in session.files.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
