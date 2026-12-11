# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    grip_box = {"left_ee": (15, 1), "right_ee": (17, 1)}
    release_box = {"left_ee": (), "right_ee": ()}
    lift_box = {"white_box": ()}

    # Each pair gives a contact change and the number of floor steps
    # to take while maintaining the resulting hand and object contacts.
    phases = [
        (grip_box, 0),
        (lift_box, 6),
        ({"white_box": (6, 1, 1)}, 0),
        (release_box, 0),
        ({"right_ee": (3, 1)}, 0),
        ({"right_ee": ()}, 0),
        (grip_box, 0),
        (lift_box, 5),
        ({"white_box": (6, 2, 1)}, 0),
        (release_box, 5),
        ({"right_ee": (4, 1)}, 0),
        ({"right_ee": ()}, 0),
        (grip_box, 0),
        (lift_box, 6),
        ({"white_box": (6, 8, 1)}, 0),
        (release_box, 2),
    ]

    walk(plan, 2)
    for contact_changes, floor_steps in phases:
        append_mode(plan, **contact_changes)
        if floor_steps:
            walk(plan, floor_steps)

    return plan


# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene