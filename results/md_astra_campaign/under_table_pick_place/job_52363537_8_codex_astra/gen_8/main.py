# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    """Extract the box through the opening and slide it into place on top."""
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    # Each phase applies its contact changes before taking its steps.
    phases = (
        ({}, 3),                                      # Approach the opening.
        ({"left_ee": (27, 1), "right_ee": (29, 1)}, 0),
        ({"white_box": (6, 1, 2)}, 2),                # Draw the box out.
        ({"white_box": (6, 1, 1)}, 0),                # Stop it on the floor.
        ({"white_box": ()}, 2),                       # Lift and reposition.
        ({"white_box": (6, 2, 2)}, 2),                # Set down and guide inward.
        ({"white_box": (6, 2, 1)}, 0),                # Stop it on the tabletop.
        ({"left_ee": (), "right_ee": ()}, 0),
    )

    for changes, steps in phases:
        if changes:
            append_mode(plan, **changes)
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