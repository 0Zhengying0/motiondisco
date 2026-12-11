# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    free = ()
    table_top = (2, 1)
    box_top = (8, 1)
    box_left = (9, 1)
    box_right = (11, 1)

    walk(plan, 2)

    climb = (
        {"right_ee": table_top},
        {"left_sole": free},
        {"left_sole": box_top},
        {"right_sole": free},
        {"right_sole": table_top},
    )
    grasp = (
        {"left_ee": box_left},
        {"right_ee": free},
        {"right_ee": box_right},
    )
    transfer = (
        {"left_sole": free, "white_box": free},
        {"left_sole": table_top},
    )

    for phase in (climb, grasp, transfer):
        for changes in phase:
            append_mode(plan, **changes)

    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene
