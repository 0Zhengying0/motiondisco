# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    left_grip = (15, 1)
    right_grip = (17, 1)

    # Each phase applies its contact changes, then walks with those contacts.
    phases = [
        # Reproduce the solved prefix through mode 20, including both stops.
        ({"left_ee": left_grip, "right_ee": right_grip}, 0),
        ({"white_box": ()}, 12),
        ({}, 4),

        # Support the box before moving the right hand to the table's side.
        ({"white_box": (6, 2, 2)}, 0),
        ({"right_ee": ()}, 0),
        ({"right_ee": (3, 2)}, 4),

        # Recover the two-handed grasp before lifting off the short table.
        ({"right_ee": ()}, 0),
        ({"right_ee": right_grip}, 0),
        ({"white_box": ()}, 6),

        # Land in double support and release once the box is supported.
        ({"white_box": (6, 8, 1)}, 0),
        ({"left_ee": (), "right_ee": ()}, 0),
    ]

    for contact_changes, steps in phases:
        if contact_changes:
            append_mode(plan, **contact_changes)
        if steps:
            walk(plan, steps)

    return plan
# EVOLVE-BLOCK-END


# This part remains fixed (not evolved)
from env import append_mode, get_default_scene, get_initial_mode, walk


def run_planning():
    """Run the contact-mode-sequence generator. Returns (contact_plan, scene)."""
    scene = get_default_scene()
    contact_plan = generate_contact_plan(scene)
    return contact_plan, scene