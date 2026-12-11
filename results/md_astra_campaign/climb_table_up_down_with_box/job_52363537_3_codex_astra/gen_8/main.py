# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grasp = {"left_ee": (9, 1), "right_ee": (11, 1)}
    release = {"left_ee": (), "right_ee": ()}
    lifted = {"white_box": ()}
    on_table = {"white_box": (6, 2, 1)}
    on_floor = {"white_box": (6, 1, 1)}

    # Each integer is a walking step count. Each dict changes one mode.
    pickup = (
        grasp,
        lifted,
        2,
        on_table,
        release,
    )

    tabletop_push = (
        4,
        {"right_ee": (3, 2)},
        {"right_sole": ()},
        {"right_sole": (1, 1), "right_ee": ()},
        {"right_ee": (12, 1)},
        {"white_box": (6, 2, 2)},
        4,
        on_table,
        {"right_ee": ()},
    )

    far_side_placement = (
        5,
        grasp,
        lifted,
        3,
        on_floor,
        2,  # Reposition the feet with the box grounded and both hands attached.
        release,
    )

    for phase in (pickup, tabletop_push, far_side_placement):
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
