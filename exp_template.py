"""
TEMPLATE for peers (Exp. 1, 2, 3A, 3B, 6).  Copy this file to exp1.py, exp2.py,
exp3a.py, exp3b.py or exp6.py - main.py picks it up automatically.

Rules so that everybody's data can be merged later:
  1. EXPERIMENT_ID must be exactly one of: exp1 exp2 exp3a exp3b exp4 exp5 exp6
  2. Do NOT open the window or call control.start()/end(): common.launch does it.
  3. Log ONE ROW PER TRIAL with logger.log(...). The base columns (participant id,
     session id, timestamp, trial_index, trial_type, stimulus, response, correct,
     rt_ms ...) are shared by everyone; add your own in EXTRA_COLUMNS.
  4. Use the shared stimuli_factory.py (square stimuli for Exp. 1-3) and gonogo.py
     (Go/No-Go engine for Exp. 1-3) rather than re-implementing them, so timing,
     sizes and feedback are identical across experiments.
"""
import random
import sys

import common
import gonogo

EXPERIMENT_ID = "exp1"                       # <- change
TITLE = "Experiment 1 - squares"             # <- change
EXTRA_COLUMNS = gonogo.GONOGO_COLUMNS        # <- add yours; Exp. 6 has no 'outcome' etc.


def run(exp, session):
    rng = random.Random(f"{session.participant_id}-{session.session_id}-{EXPERIMENT_ID}")
    logger = session.logger(EXPERIMENT_ID, EXTRA_COLUMNS)
    try:
        # 1) build the trial list (see exp4.py / exp5.py for a complete example)
        # 2) show instructions
        # 3) run: gonogo.run_stream(exp, session, logger, trials, lib)
        #    or, for a custom task (Exp. 6, colour judgement), loop over trials yourself:
        #        logger.log(trial_index=i, trial_type="potential", stimulus="...",
        #                   response="b", correct=1, rt_ms=480.2)
        raise NotImplementedError("copy me and fill me in")
    finally:
        logger.close()


if __name__ == "__main__":
    common.run_standalone(sys.modules[__name__])
