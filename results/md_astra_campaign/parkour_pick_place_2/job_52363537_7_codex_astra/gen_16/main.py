# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    short_top = (2, 1)
    grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release = {"left_ee": (), "right_ee": ()}
    lift = {"white_box": ()}

    # Each integer is one complete walk ending in double support.
    # Each dictionary changes contacts in a single mode.
    stage_box = (
        grasp,
        lift,
        3,
        {"white_box": (6, 2, 1)},
        release,
    )
    climb = (
        {"left_ee": short_top, "right_ee": short_top},
        {"right_sole": ()},
        {"left_sole": ()},
        {"right_sole": short_top},
        {"left_sole": short_top},
        release,
        2,
    )
    transfer_box = (
        grasp,
        lift,
        3,
        2,  # Start the repair walk from the preceding double-support stance.
        {"white_box": (6, 8, 1)},
        release,
    )

    for phase in (stage_box, climb, transfer_box):
        for action in phase:
            if isinstance(action, int):
                walk(plan, action)
            else:
                append_mode(plan, **action)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
