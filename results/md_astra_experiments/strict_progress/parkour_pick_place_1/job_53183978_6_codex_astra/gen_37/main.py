# Fixed (not evolved): rewrites of the block below that dropped their own
# typing import failed with "name 'List' is not defined".
from __future__ import annotations

from typing import Any, Dict, List, Tuple

# EVOLVE-BLOCK-START
def generate_contact_plan(scene: List[Dict[str, Any]]) -> Dict[str, List[Tuple]]:
    plan = {ch: list(seq) for ch, seq in get_initial_mode().items()}

    hands_free = {"left_ee": (), "right_ee": ()}
    side_grasp = {"left_ee": (15, 1), "right_ee": (17, 1)}

    # Each row changes contacts in double support, then optionally walks.
    phases = [
        ({"left_ee": (14, 1)}, 0),
        ({"white_box": (6, 1, 2)}, 5),

        # Park the box while the right palm locates the +Y side of the table.
        ({"white_box": (6, 1, 1), "right_ee": (3, 1)}, 0),
        (hands_free, 2),

        # Lift from the floor and stage the box on the short tabletop.
        (side_grasp, 0),
        ({"white_box": ()}, 2),
        ({"white_box": (6, 2, 1)}, 0),
        (hands_free, 5),

        # Round the corner with empty hands and locate the +X face.
        ({"right_ee": (4, 1)}, 0),
        ({"right_ee": ()}, 2),

        # Regrasp from the gap and carry to the tall table.
        (side_grasp, 0),
        ({"white_box": ()}, 5),
        ({"white_box": (6, 8, 1)}, 0),
        (hands_free, 2),
    ]

    for changes, steps in phases:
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